let categoriesList = [];

async function loadCategories() {
    const errorBox = document.getElementById("categoriesError");
    const container = document.getElementById("categoriesContainer");
    const countLabel = document.getElementById("categoriesCountLabel");

    errorBox.innerHTML = "";
    container.innerHTML = `
        <div class="loading-state">
            <div class="spinner"></div>
            <span>Loading categories...</span>
        </div>
    `;

    const search = document.getElementById("searchCategoryInput").value.trim();
    const query = search ? `?search=${encodeURIComponent(search)}` : "";

    try {
        categoriesList = await apiRequest(`/categories${query}`);
        countLabel.textContent = `${categoriesList.length} category(ies) found`;
        renderCategories(categoriesList);
    } catch (err) {
        countLabel.textContent = "Failed to load categories";
        errorBox.innerHTML = `
            <div class="alert-banner error">
                <span>${escapeHtml(err.message)}</span>
                <button type="button" class="btn btn-secondary btn-sm" onclick="loadCategories()">Retry</button>
            </div>
        `;
        container.innerHTML = `<div class="empty-state">Unable to load categories.</div>`;
    }
}

function renderCategories(categories) {
    const container = document.getElementById("categoriesContainer");
    if (!categories || categories.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <p style="margin:0;">No categories found.</p>
                <button type="button" class="btn btn-primary btn-sm" onclick="openCategoryModal()">+ Add Category</button>
            </div>
        `;
        return;
    }

    const cards = categories
        .map(
            (cat) => `
            <article class="category-card">
                <div>
                    <div class="category-card-top">
                        <h3>${escapeHtml(cat.name)}</h3>
                        <span class="badge ${cat.product_count > 0 ? "badge-success" : "badge-neutral"}">
                            ${cat.product_count} product(s)
                        </span>
                    </div>
                    <p class="category-desc">
                        ${escapeHtml(cat.description || "No description provided.")}
                    </p>
                    <div class="cell-secondary" style="margin-top:10px;">
                        Created ${formatDate(cat.created_at)}
                    </div>
                </div>
                <div class="category-card-footer">
                    <button type="button" class="btn btn-secondary btn-sm" onclick="viewCategoryProducts(${cat.id})">
                        View Products (${cat.product_count})
                    </button>
                    <div class="table-actions">
                        <button type="button" class="btn btn-secondary btn-sm" onclick="openCategoryModal(${cat.id})">Edit</button>
                        <button type="button" class="btn btn-danger btn-sm" onclick="handleDeleteCategory(${cat.id})">Delete</button>
                    </div>
                </div>
            </article>
        `
        )
        .join("");

    container.innerHTML = `<div class="cards-grid">${cards}</div>`;
}

function openCategoryModal(categoryId = null) {
    const backdrop = document.getElementById("categoryModalBackdrop");
    const title = document.getElementById("categoryModalTitle");
    const formError = document.getElementById("categoryFormError");
    const form = document.getElementById("categoryForm");

    form.reset();
    formError.innerHTML = "";
    document.getElementById("categoryId").value = "";

    if (categoryId) {
        const category = categoriesList.find((c) => c.id === Number(categoryId));
        if (!category) {
            showToast("Category not found.", "error");
            return;
        }
        title.textContent = "Edit Category";
        document.getElementById("categoryId").value = category.id;
        document.getElementById("categoryName").value = category.name;
        document.getElementById("categoryDescription").value = category.description || "";
    } else {
        title.textContent = "Add Category";
    }

    backdrop.classList.add("open");
    document.getElementById("categoryName").focus();
}

function closeCategoryModal() {
    document.getElementById("categoryModalBackdrop").classList.remove("open");
}

async function saveCategory(event) {
    event.preventDefault();
    const formError = document.getElementById("categoryFormError");
    const saveBtn = document.getElementById("saveCategoryBtn");
    formError.innerHTML = "";

    const id = document.getElementById("categoryId").value;
    const name = document.getElementById("categoryName").value.trim();
    const description = document.getElementById("categoryDescription").value.trim();

    if (name.length < 2) {
        formError.innerHTML = `<div class="alert-banner error">Category name must be at least 2 characters.</div>`;
        return;
    }

    const payload = {
        name,
        description: description || null,
    };

    saveBtn.disabled = true;
    saveBtn.textContent = "Saving...";

    try {
        if (id) {
            await apiRequest(`/categories/${id}`, {
                method: "PUT",
                body: JSON.stringify(payload),
            });
            showToast("Category updated successfully.", "success");
        } else {
            await apiRequest("/categories", {
                method: "POST",
                body: JSON.stringify(payload),
            });
            showToast("Category created successfully.", "success");
        }
        closeCategoryModal();
        await loadCategories();
    } catch (err) {
        formError.innerHTML = `<div class="alert-banner error">${escapeHtml(err.message)}</div>`;
    } finally {
        saveBtn.disabled = false;
        saveBtn.textContent = "Save Category";
    }
}

async function viewCategoryProducts(categoryId) {
    const backdrop = document.getElementById("categoryProductsBackdrop");
    const title = document.getElementById("categoryProductsTitle");
    const body = document.getElementById("categoryProductsBody");

    title.textContent = "Category Products";
    body.innerHTML = `<div class="loading-state"><div class="spinner"></div><span>Loading category products...</span></div>`;
    backdrop.classList.add("open");

    try {
        const detail = await apiRequest(`/categories/${categoryId}`);
        title.textContent = `${detail.name} — ${detail.product_count} Product(s)`;

        if (!detail.products || detail.products.length === 0) {
            body.innerHTML = `
                <div class="empty-state">
                    <p style="margin:0;">No products are currently assigned to <strong>${escapeHtml(detail.name)}</strong>.</p>
                </div>
            `;
            return;
        }

        const rows = detail.products
            .map(
                (p) => `
                <tr>
                    <td>
                        <div class="cell-primary">${escapeHtml(p.name)}</div>
                        <div class="cell-secondary">${escapeHtml(p.description || "No description")}</div>
                    </td>
                    <td class="cell-primary">${formatCurrency(p.price)}</td>
                    <td>${stockBadge(p.stock_quantity)}</td>
                    <td>
                        <a href="products.html?edit=${p.id}" class="btn btn-secondary btn-sm">Edit Product</a>
                    </td>
                </tr>
            `
            )
            .join("");

        body.innerHTML = `
            <p style="margin:0;color:var(--text-secondary);">${escapeHtml(detail.description || "")}</p>
            <div class="table-responsive">
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Product</th>
                            <th>Price</th>
                            <th>Stock</th>
                            <th>Action</th>
                        </tr>
                    </thead>
                    <tbody>${rows}</tbody>
                </table>
            </div>
        `;
    } catch (err) {
        body.innerHTML = `<div class="alert-banner error">${escapeHtml(err.message)}</div>`;
    }
}

async function handleDeleteCategory(categoryId) {
    const category = categoriesList.find((c) => c.id === categoryId);
    if (category && category.product_count > 0) {
        showToast(
            `Cannot delete "${category.name}" because ${category.product_count} product(s) are assigned to it. Reassign or remove those products first.`,
            "warning",
            6000
        );
        return;
    }

    const confirmed = await confirmDialog({
        title: "Delete Category",
        message: `Are you sure you want to delete "${category ? category.name : "this category"}"?`,
        confirmText: "Delete Category",
        danger: true,
    });
    if (!confirmed) return;

    try {
        await apiRequest(`/categories/${categoryId}`, { method: "DELETE" });
        showToast("Category deleted successfully.", "success");
        await loadCategories();
    } catch (err) {
        showToast(err.message, "error", 6000);
    }
}

document.addEventListener("DOMContentLoaded", async () => {
    document.getElementById("addCategoryBtn").addEventListener("click", () => openCategoryModal());
    document.getElementById("closeCategoryModal").addEventListener("click", closeCategoryModal);
    document.getElementById("cancelCategoryBtn").addEventListener("click", closeCategoryModal);
    document.getElementById("categoryForm").addEventListener("submit", saveCategory);

    document.getElementById("closeCategoryProductsModal").addEventListener("click", () => {
        document.getElementById("categoryProductsBackdrop").classList.remove("open");
    });
    document.getElementById("closeCategoryProductsFooterBtn").addEventListener("click", () => {
        document.getElementById("categoryProductsBackdrop").classList.remove("open");
    });

    document.getElementById("searchCategoryInput").addEventListener("input", debounce(loadCategories, 280));
    document.getElementById("clearCategorySearchBtn").addEventListener("click", () => {
        document.getElementById("searchCategoryInput").value = "";
        loadCategories();
    });

    await loadCategories();

    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get("action") === "new") {
        openCategoryModal();
    }
});
