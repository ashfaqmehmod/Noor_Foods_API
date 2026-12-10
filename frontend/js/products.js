let categoriesCache = [];
let productsCache = [];

async function loadCategoriesOptions() {
    try {
        categoriesCache = await apiRequest("/categories");
        const filterSelect = document.getElementById("categoryFilter");
        const formSelect = document.getElementById("productCategory");

        const currentFilter = filterSelect.value;
        filterSelect.innerHTML = `<option value="">All Categories</option>` +
            categoriesCache
                .map((c) => `<option value="${c.id}">${escapeHtml(c.name)}</option>`)
                .join("");
        filterSelect.value = currentFilter;

        formSelect.innerHTML = `<option value="">Select category...</option>` +
            categoriesCache
                .map((c) => `<option value="${c.id}">${escapeHtml(c.name)}</option>`)
                .join("");
    } catch (err) {
        showToast(`Failed to load categories: ${err.message}`, "error");
    }
}

async function loadProducts() {
    const errorBox = document.getElementById("productsError");
    const container = document.getElementById("productsTableContainer");
    const countLabel = document.getElementById("productsCountLabel");

    errorBox.innerHTML = "";
    container.innerHTML = `
        <div class="loading-state">
            <div class="spinner"></div>
            <span>Loading products...</span>
        </div>
    `;

    const params = new URLSearchParams();
    const search = document.getElementById("searchInput").value.trim();
    const categoryId = document.getElementById("categoryFilter").value;
    const stockStatus = document.getElementById("stockFilter").value;

    if (search) params.set("search", search);
    if (categoryId) params.set("category_id", categoryId);
    if (stockStatus) params.set("stock_status", stockStatus);

    const query = params.toString() ? `?${params.toString()}` : "";

    try {
        productsCache = await apiRequest(`/products${query}`);
        countLabel.textContent = `${productsCache.length} product(s) found`;
        renderProductsTable(productsCache);
    } catch (err) {
        countLabel.textContent = "Failed to load products";
        errorBox.innerHTML = `
            <div class="alert-banner error">
                <span>${escapeHtml(err.message)}</span>
                <button type="button" class="btn btn-secondary btn-sm" onclick="loadProducts()">Retry</button>
            </div>
        `;
        container.innerHTML = `<div class="empty-state">Unable to load products.</div>`;
    }
}

function renderProductsTable(products) {
    const container = document.getElementById("productsTableContainer");
    if (!products || products.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <p style="margin:0;">No products match your current search or filters.</p>
                <button type="button" class="btn btn-primary btn-sm" onclick="openProductModal()">+ Add Product</button>
            </div>
        `;
        return;
    }

    const rows = products
        .map(
            (p) => `
            <tr>
                <td>
                    <div class="cell-primary">${escapeHtml(p.name)}</div>
                    <div class="cell-secondary">${escapeHtml(p.description || "No description")}</div>
                </td>
                <td><span class="badge badge-neutral">${escapeHtml(p.category_name || "—")}</span></td>
                <td class="cell-primary">${formatCurrency(p.price)}</td>
                <td>${stockBadge(p.stock_quantity)}</td>
                <td>${formatDate(p.updated_at)}</td>
                <td>
                    <div class="table-actions">
                        <button type="button" class="btn btn-secondary btn-sm" onclick="viewProduct(${p.id})">View</button>
                        <button type="button" class="btn btn-secondary btn-sm" onclick="openProductModal(${p.id})">Edit</button>
                        <button type="button" class="btn btn-danger btn-sm" onclick="handleDeleteProduct(${p.id})">Delete</button>
                    </div>
                </td>
            </tr>
        `
        )
        .join("");

    container.innerHTML = `
        <div class="table-responsive">
            <table class="data-table">
                <thead>
                    <tr>
                        <th>Product</th>
                        <th>Category</th>
                        <th>Price</th>
                        <th>Inventory</th>
                        <th>Updated</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>${rows}</tbody>
            </table>
        </div>
    `;
}

async function openProductModal(productId = null) {
    if (categoriesCache.length === 0) {
        await loadCategoriesOptions();
    }

    const backdrop = document.getElementById("productModalBackdrop");
    const title = document.getElementById("productModalTitle");
    const formError = document.getElementById("productFormError");
    const form = document.getElementById("productForm");

    form.reset();
    formError.innerHTML = "";
    document.getElementById("productId").value = "";

    if (productId) {
        title.textContent = "Edit Product";
        let product = productsCache.find((p) => p.id === Number(productId));
        if (!product) {
            try {
                product = await apiRequest(`/products/${productId}`);
            } catch (err) {
                showToast(err.message, "error");
                return;
            }
        }
        document.getElementById("productId").value = product.id;
        document.getElementById("productName").value = product.name;
        document.getElementById("productCategory").value = String(product.category_id);
        document.getElementById("productPrice").value = Number(product.price).toFixed(2);
        document.getElementById("productStock").value = product.stock_quantity;
        document.getElementById("productDescription").value = product.description || "";
    } else {
        title.textContent = "Add Product";
        document.getElementById("productStock").value = "0";
    }

    backdrop.classList.add("open");
    document.getElementById("productName").focus();
}

function closeProductModal() {
    document.getElementById("productModalBackdrop").classList.remove("open");
}

async function saveProduct(event) {
    event.preventDefault();
    const formError = document.getElementById("productFormError");
    const saveBtn = document.getElementById("saveProductBtn");
    formError.innerHTML = "";

    const id = document.getElementById("productId").value;
    const name = document.getElementById("productName").value.trim();
    const categoryId = Number(document.getElementById("productCategory").value);
    const price = Number(document.getElementById("productPrice").value);
    const stockQuantity = Number(document.getElementById("productStock").value);
    const description = document.getElementById("productDescription").value.trim();

    if (name.length < 2) {
        formError.innerHTML = `<div class="alert-banner error">Product name must be at least 2 characters.</div>`;
        return;
    }
    if (!categoryId) {
        formError.innerHTML = `<div class="alert-banner error">Please select a category.</div>`;
        return;
    }
    if (!Number.isFinite(price) || price <= 0) {
        formError.innerHTML = `<div class="alert-banner error">Price must be greater than 0.</div>`;
        return;
    }
    if (!Number.isInteger(stockQuantity) || stockQuantity < 0) {
        formError.innerHTML = `<div class="alert-banner error">Stock quantity must be a whole number (0 or greater).</div>`;
        return;
    }

    const payload = {
        name,
        category_id: categoryId,
        price: price.toFixed(2),
        stock_quantity: stockQuantity,
        description: description || null,
    };

    saveBtn.disabled = true;
    saveBtn.textContent = "Saving...";

    try {
        if (id) {
            await apiRequest(`/products/${id}`, {
                method: "PUT",
                body: JSON.stringify(payload),
            });
            showToast("Product updated successfully.", "success");
        } else {
            await apiRequest("/products", {
                method: "POST",
                body: JSON.stringify(payload),
            });
            showToast("Product added successfully.", "success");
        }
        closeProductModal();
        await loadProducts();
    } catch (err) {
        formError.innerHTML = `<div class="alert-banner error">${escapeHtml(err.message)}</div>`;
    } finally {
        saveBtn.disabled = false;
        saveBtn.textContent = "Save Product";
    }
}

async function viewProduct(productId) {
    const backdrop = document.getElementById("productDetailBackdrop");
    const body = document.getElementById("productDetailBody");
    body.innerHTML = `<div class="loading-state"><div class="spinner"></div><span>Loading details...</span></div>`;
    backdrop.classList.add("open");

    try {
        const p = await apiRequest(`/products/${productId}`);
        body.innerHTML = `
            <div class="detail-grid">
                <div>
                    <div class="detail-item-label">Product Name</div>
                    <div class="detail-item-value">${escapeHtml(p.name)}</div>
                </div>
                <div>
                    <div class="detail-item-label">Category</div>
                    <div class="detail-item-value">${escapeHtml(p.category_name || "—")}</div>
                </div>
                <div>
                    <div class="detail-item-label">Unit Price</div>
                    <div class="detail-item-value">${formatCurrency(p.price)}</div>
                </div>
                <div>
                    <div class="detail-item-label">Available Stock</div>
                    <div class="detail-item-value">${stockBadge(p.stock_quantity)}</div>
                </div>
                <div>
                    <div class="detail-item-label">Created</div>
                    <div class="detail-item-value">${formatDateTime(p.created_at)}</div>
                </div>
                <div>
                    <div class="detail-item-label">Last Updated</div>
                    <div class="detail-item-value">${formatDateTime(p.updated_at)}</div>
                </div>
            </div>
            <div>
                <div class="detail-item-label">Description</div>
                <p style="margin:6px 0 0;color:var(--text-secondary);">
                    ${escapeHtml(p.description || "No description provided.")}
                </p>
            </div>
        `;
    } catch (err) {
        body.innerHTML = `<div class="alert-banner error">${escapeHtml(err.message)}</div>`;
    }
}

async function handleDeleteProduct(productId) {
    const product = productsCache.find((p) => p.id === productId);
    const confirmed = await confirmDialog({
        title: "Delete Product",
        message: `Are you sure you want to delete "${product ? product.name : "this product"}"? This action cannot be undone.`,
        confirmText: "Delete Product",
        danger: true,
    });
    if (!confirmed) return;

    try {
        await apiRequest(`/products/${productId}`, { method: "DELETE" });
        showToast("Product deleted successfully.", "success");
        await loadProducts();
    } catch (err) {
        showToast(err.message, "error", 6000);
    }
}

document.addEventListener("DOMContentLoaded", async () => {
    const urlParams = new URLSearchParams(window.location.search);
    const initialStock = urlParams.get("stock");
    if (initialStock) {
        document.getElementById("stockFilter").value = initialStock;
    }

    document.getElementById("addProductBtn").addEventListener("click", () => openProductModal());
    document.getElementById("closeProductModal").addEventListener("click", closeProductModal);
    document.getElementById("cancelProductBtn").addEventListener("click", closeProductModal);
    document.getElementById("productForm").addEventListener("submit", saveProduct);

    document.getElementById("closeDetailModal").addEventListener("click", () => {
        document.getElementById("productDetailBackdrop").classList.remove("open");
    });
    document.getElementById("closeDetailFooterBtn").addEventListener("click", () => {
        document.getElementById("productDetailBackdrop").classList.remove("open");
    });

    document.getElementById("searchInput").addEventListener("input", debounce(loadProducts, 280));
    document.getElementById("categoryFilter").addEventListener("change", loadProducts);
    document.getElementById("stockFilter").addEventListener("change", loadProducts);
    document.getElementById("clearFiltersBtn").addEventListener("click", () => {
        document.getElementById("searchInput").value = "";
        document.getElementById("categoryFilter").value = "";
        document.getElementById("stockFilter").value = "";
        loadProducts();
    });

    await loadCategoriesOptions();
    await loadProducts();

    if (urlParams.get("action") === "new") {
        openProductModal();
    } else if (urlParams.get("edit")) {
        openProductModal(Number(urlParams.get("edit")));
    }
});
