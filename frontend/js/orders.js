let ordersCache = [];
let availableProducts = [];
let editingOriginalOrder = null;

async function fetchProductsForOrderForm() {
    availableProducts = await apiRequest("/products?limit=500");
}

async function loadOrders() {
    const errorBox = document.getElementById("ordersError");
    const container = document.getElementById("ordersTableContainer");
    const countLabel = document.getElementById("ordersCountLabel");

    errorBox.innerHTML = "";
    container.innerHTML = `
        <div class="loading-state">
            <div class="spinner"></div>
            <span>Loading orders...</span>
        </div>
    `;

    const params = new URLSearchParams();
    const search = document.getElementById("searchOrderInput").value.trim();
    const status = document.getElementById("statusFilter").value;
    const dateFrom = document.getElementById("dateFromFilter").value;
    const dateTo = document.getElementById("dateToFilter").value;

    if (search) params.set("search", search);
    if (status) params.set("status", status);
    if (dateFrom) params.set("date_from", dateFrom);
    if (dateTo) params.set("date_to", dateTo);

    const query = params.toString() ? `?${params.toString()}` : "";

    try {
        ordersCache = await apiRequest(`/orders${query}`);
        countLabel.textContent = `${ordersCache.length} order(s) found`;
        renderOrdersTable(ordersCache);
    } catch (err) {
        countLabel.textContent = "Failed to load orders";
        errorBox.innerHTML = `
            <div class="alert-banner error">
                <span>${escapeHtml(err.message)}</span>
                <button type="button" class="btn btn-secondary btn-sm" onclick="loadOrders()">Retry</button>
            </div>
        `;
        container.innerHTML = `<div class="empty-state">Unable to load orders.</div>`;
    }
}

function renderOrdersTable(orders) {
    const container = document.getElementById("ordersTableContainer");
    if (!orders || orders.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <p style="margin:0;">No orders match your current filters.</p>
                <button type="button" class="btn btn-primary btn-sm" onclick="openOrderModal()">+ Create Order</button>
            </div>
        `;
        return;
    }

    const rows = orders
        .map((order) => {
            const itemsSummary = order.items
                .map((i) => `${escapeHtml(i.product_name)} &times;${i.quantity}`)
                .join(", ");
            const canCancel = !["Delivered", "Cancelled"].includes(order.status);

            return `
                <tr>
                    <td>
                        <div class="cell-primary">#${order.id}</div>
                        <div class="cell-secondary">${formatDate(order.created_at)}</div>
                    </td>
                    <td>
                        <div class="cell-primary">${escapeHtml(order.customer_name)}</div>
                        <div class="cell-secondary">${escapeHtml(order.customer_email)} &bull; ${escapeHtml(order.customer_phone)}</div>
                    </td>
                    <td>
                        <div class="cell-primary">${order.item_count} unit(s)</div>
                        <div class="cell-secondary">${itemsSummary || "—"}</div>
                    </td>
                    <td class="cell-primary">${formatCurrency(order.total_amount)}</td>
                    <td>${statusBadge(order.status)}</td>
                    <td>
                        <div class="table-actions">
                            <button type="button" class="btn btn-secondary btn-sm" onclick="viewOrderDetails(${order.id})">View</button>
                            <button type="button" class="btn btn-secondary btn-sm" onclick="openOrderModal(${order.id})">Edit</button>
                            ${canCancel ? `<button type="button" class="btn btn-secondary btn-sm" onclick="handleCancelOrder(${order.id})">Cancel</button>` : ""}
                            <button type="button" class="btn btn-danger btn-sm" onclick="handleDeleteOrder(${order.id})">Delete</button>
                        </div>
                    </td>
                </tr>
            `;
        })
        .join("");

    container.innerHTML = `
        <div class="table-responsive">
            <table class="data-table">
                <thead>
                    <tr>
                        <th>Order</th>
                        <th>Customer</th>
                        <th>Products</th>
                        <th>Total</th>
                        <th>Status</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>${rows}</tbody>
            </table>
        </div>
    `;
}

function getEffectiveStockForProduct(productId) {
    const product = availableProducts.find((p) => p.id === Number(productId));
    if (!product) return 0;

    let alreadyHeldInEditedOrder = 0;
    if (editingOriginalOrder && !["Delivered", "Cancelled"].includes(editingOriginalOrder.status)) {
        for (const item of editingOriginalOrder.items) {
            if (item.product_id === product.id) {
                alreadyHeldInEditedOrder += item.quantity;
            }
        }
    }
    return product.stock_quantity + alreadyHeldInEditedOrder;
}

function addOrderItemRow(selectedProductId = "", quantity = 1, locked = false) {
    const container = document.getElementById("orderItemsRows");
    const row = document.createElement("div");
    row.className = "order-item-row";

    const optionsHtml = availableProducts
        .map((p) => {
            const maxQty = getEffectiveStockForProduct(p.id);
            const selected = Number(selectedProductId) === p.id ? "selected" : "";
            return `<option value="${p.id}" ${selected}>${escapeHtml(p.name)} — ${formatCurrency(p.price)} (Avail: ${maxQty})</option>`;
        })
        .join("");

    row.innerHTML = `
        <div class="field">
            <label>Product</label>
            <select class="select order-item-product" ${locked ? "disabled" : ""} required>
                <option value="">Select product...</option>
                ${optionsHtml}
            </select>
        </div>
        <div class="field">
            <label>Qty</label>
            <input type="number" class="input order-item-qty" min="1" step="1" value="${quantity}" ${locked ? "disabled" : ""} required>
        </div>
        <div class="field">
            <label>Subtotal</label>
            <div class="order-subtotal-readout">Rs. 0.00</div>
        </div>
        <div>
            <button type="button" class="btn btn-danger btn-icon remove-item-btn" title="Remove item" ${locked ? "disabled" : ""}>&times;</button>
        </div>
    `;

    const productSelect = row.querySelector(".order-item-product");
    const qtyInput = row.querySelector(".order-item-qty");
    const removeBtn = row.querySelector(".remove-item-btn");

    productSelect.addEventListener("change", updateOrderTotalsPreview);
    qtyInput.addEventListener("input", updateOrderTotalsPreview);
    removeBtn.addEventListener("click", () => {
        if (container.children.length > 1) {
            row.remove();
            updateOrderTotalsPreview();
        } else {
            showToast("An order must contain at least one product.", "warning");
        }
    });

    container.appendChild(row);
    updateOrderTotalsPreview();
}

function updateOrderTotalsPreview() {
    const rows = document.querySelectorAll("#orderItemsRows .order-item-row");
    let grandTotal = 0;

    rows.forEach((row) => {
        const pid = Number(row.querySelector(".order-item-product").value);
        const qty = Number(row.querySelector(".order-item-qty").value || 0);
        const readout = row.querySelector(".order-subtotal-readout");
        const product = availableProducts.find((p) => p.id === pid);

        if (product && qty > 0) {
            const subtotal = Number(product.price) * qty;
            grandTotal += subtotal;
            readout.textContent = formatCurrency(subtotal);
        } else {
            readout.textContent = "Rs. 0.00";
        }
    });

    document.getElementById("orderGrandTotal").textContent = formatCurrency(grandTotal);
}

async function openOrderModal(orderId = null) {
    const backdrop = document.getElementById("orderModalBackdrop");
    const title = document.getElementById("orderModalTitle");
    const formError = document.getElementById("orderFormError");
    const statusSelect = document.getElementById("orderStatus");
    const addRowBtn = document.getElementById("addOrderItemRowBtn");
    const saveBtn = document.getElementById("saveOrderBtn");
    const itemsRows = document.getElementById("orderItemsRows");

    formError.innerHTML = "";
    document.getElementById("orderForm").reset();
    document.getElementById("orderId").value = "";
    itemsRows.innerHTML = "";
    editingOriginalOrder = null;

    try {
        await fetchProductsForOrderForm();
    } catch (err) {
        showToast(`Failed to load products: ${err.message}`, "error");
        return;
    }

    if (orderId) {
        let order;
        try {
            order = await apiRequest(`/orders/${orderId}`);
        } catch (err) {
            showToast(err.message, "error");
            return;
        }
        editingOriginalOrder = order;
        title.textContent = `Edit Order #${order.id}`;
        saveBtn.textContent = "Update Order";
        document.getElementById("orderId").value = order.id;
        document.getElementById("customerName").value = order.customer_name;
        document.getElementById("customerEmail").value = order.customer_email;
        document.getElementById("customerPhone").value = order.customer_phone;

        const isLockedItems = ["Delivered", "Cancelled"].includes(order.status);
        statusSelect.disabled = order.status === "Cancelled";
        statusSelect.innerHTML = `
            <option value="Pending">Pending</option>
            <option value="Processing">Processing</option>
            <option value="Shipped">Shipped</option>
            <option value="Delivered">Delivered</option>
            <option value="Cancelled">Cancelled</option>
        `;
        statusSelect.value = order.status;
        addRowBtn.disabled = isLockedItems;

        if (isLockedItems) {
            formError.innerHTML = `
                <div class="alert-banner warning">
                    <span>Items cannot be edited because this order is ${escapeHtml(order.status)}. Customer contact details remain editable.</span>
                </div>
            `;
        }

        order.items.forEach((item) => {
            addOrderItemRow(item.product_id, item.quantity, isLockedItems);
        });
    } else {
        title.textContent = "Create New Order";
        saveBtn.textContent = "Confirm Order";
        statusSelect.disabled = false;
        statusSelect.innerHTML = `
            <option value="Pending">Pending</option>
            <option value="Processing">Processing</option>
            <option value="Shipped">Shipped</option>
            <option value="Delivered">Delivered</option>
        `;
        statusSelect.value = "Pending";
        addRowBtn.disabled = false;
        addOrderItemRow();
    }

    backdrop.classList.add("open");
    document.getElementById("customerName").focus();
}

function closeOrderModal() {
    document.getElementById("orderModalBackdrop").classList.remove("open");
}

async function saveOrder(event) {
    event.preventDefault();
    const formError = document.getElementById("orderFormError");
    const saveBtn = document.getElementById("saveOrderBtn");
    formError.innerHTML = "";

    const id = document.getElementById("orderId").value;
    const customerName = document.getElementById("customerName").value.trim();
    const customerEmail = document.getElementById("customerEmail").value.trim();
    const customerPhone = document.getElementById("customerPhone").value.trim();
    const status = document.getElementById("orderStatus").value;

    if (customerName.length < 2) {
        formError.innerHTML = `<div class="alert-banner error">Customer name must be at least 2 characters.</div>`;
        return;
    }
    if (!customerEmail || !customerEmail.includes("@")) {
        formError.innerHTML = `<div class="alert-banner error">Please enter a valid customer email address.</div>`;
        return;
    }
    if (customerPhone.length < 5) {
        formError.innerHTML = `<div class="alert-banner error">Please enter a valid phone number.</div>`;
        return;
    }

    const itemsLocked = editingOriginalOrder && ["Delivered", "Cancelled"].includes(editingOriginalOrder.status);
    let itemsPayload = null;

    if (!itemsLocked) {
        const rows = document.querySelectorAll("#orderItemsRows .order-item-row");
        const aggregated = new Map();

        for (const row of rows) {
            const pid = Number(row.querySelector(".order-item-product").value);
            const qty = Number(row.querySelector(".order-item-qty").value);
            if (!pid) {
                formError.innerHTML = `<div class="alert-banner error">Please select a product for every line item.</div>`;
                return;
            }
            if (!Number.isInteger(qty) || qty <= 0) {
                formError.innerHTML = `<div class="alert-banner error">Item quantities must be whole numbers greater than 0.</div>`;
                return;
            }
            aggregated.set(pid, (aggregated.get(pid) || 0) + qty);
        }

        if (aggregated.size === 0) {
            formError.innerHTML = `<div class="alert-banner error">Please add at least one product to the order.</div>`;
            return;
        }

        for (const [pid, totalQty] of aggregated.entries()) {
            const maxAllowed = getEffectiveStockForProduct(pid);
            const product = availableProducts.find((p) => p.id === pid);
            if (totalQty > maxAllowed) {
                formError.innerHTML = `<div class="alert-banner error">Insufficient stock for "${escapeHtml(product ? product.name : pid)}". Available: ${maxAllowed}, requested: ${totalQty}.</div>`;
                return;
            }
        }

        itemsPayload = Array.from(aggregated.entries()).map(([product_id, quantity]) => ({
            product_id,
            quantity,
        }));
    }

    saveBtn.disabled = true;
    saveBtn.textContent = "Saving...";

    try {
        if (id) {
            const payload = {
                customer_name: customerName,
                customer_email: customerEmail,
                customer_phone: customerPhone,
                status,
            };
            if (!itemsLocked && status !== "Cancelled") {
                payload.items = itemsPayload;
            }
            await apiRequest(`/orders/${id}`, {
                method: "PUT",
                body: JSON.stringify(payload),
            });
            showToast(`Order #${id} updated successfully.`, "success");
        } else {
            await apiRequest("/orders", {
                method: "POST",
                body: JSON.stringify({
                    customer_name: customerName,
                    customer_email: customerEmail,
                    customer_phone: customerPhone,
                    status,
                    items: itemsPayload,
                }),
            });
            showToast("Order created and inventory updated.", "success");
        }
        closeOrderModal();
        await loadOrders();
    } catch (err) {
        formError.innerHTML = `<div class="alert-banner error">${escapeHtml(err.message)}</div>`;
    } finally {
        saveBtn.disabled = false;
        saveBtn.textContent = id ? "Update Order" : "Confirm Order";
    }
}

async function viewOrderDetails(orderId) {
    const backdrop = document.getElementById("orderDetailBackdrop");
    const title = document.getElementById("orderDetailTitle");
    const body = document.getElementById("orderDetailBody");
    const footer = document.getElementById("orderDetailFooter");

    title.textContent = `Order #${orderId}`;
    body.innerHTML = `<div class="loading-state"><div class="spinner"></div><span>Loading order details...</span></div>`;
    footer.innerHTML = `<button type="button" class="btn btn-secondary" onclick="closeOrderDetailModal()">Close</button>`;
    backdrop.classList.add("open");

    try {
        const order = await apiRequest(`/orders/${orderId}`);
        const itemsRows = order.items
            .map(
                (item) => `
                <tr>
                    <td class="cell-primary">${escapeHtml(item.product_name)}</td>
                    <td>${item.quantity}</td>
                    <td>${formatCurrency(item.unit_price)}</td>
                    <td class="cell-primary">${formatCurrency(item.subtotal)}</td>
                </tr>
            `
            )
            .join("");

        const isCancelled = order.status === "Cancelled";
        const canCancel = !["Delivered", "Cancelled"].includes(order.status);

        body.innerHTML = `
            <div class="detail-grid">
                <div>
                    <div class="detail-item-label">Customer Name</div>
                    <div class="detail-item-value">${escapeHtml(order.customer_name)}</div>
                </div>
                <div>
                    <div class="detail-item-label">Status</div>
                    <div class="detail-item-value">${statusBadge(order.status)}</div>
                </div>
                <div>
                    <div class="detail-item-label">Email</div>
                    <div class="detail-item-value">${escapeHtml(order.customer_email)}</div>
                </div>
                <div>
                    <div class="detail-item-label">Phone</div>
                    <div class="detail-item-value">${escapeHtml(order.customer_phone)}</div>
                </div>
                <div>
                    <div class="detail-item-label">Created At</div>
                    <div class="detail-item-value">${formatDateTime(order.created_at)}</div>
                </div>
                <div>
                    <div class="detail-item-label">Last Updated</div>
                    <div class="detail-item-value">${formatDateTime(order.updated_at)}</div>
                </div>
            </div>

            <div class="table-responsive">
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Product</th>
                            <th>Quantity</th>
                            <th>Unit Price</th>
                            <th>Subtotal</th>
                        </tr>
                    </thead>
                    <tbody>${itemsRows}</tbody>
                </table>
            </div>

            <div class="order-total-bar">
                <span>Total Amount (${order.item_count} units)</span>
                <span>${formatCurrency(order.total_amount)}</span>
            </div>

            ${
                !isCancelled
                    ? `
                <div class="toolbar" style="padding:12px 14px;">
                    <div class="field field-grow">
                        <label for="detailStatusSelect">Update Order Status</label>
                        <select id="detailStatusSelect" class="select">
                            <option value="Pending" ${order.status === "Pending" ? "selected" : ""}>Pending</option>
                            <option value="Processing" ${order.status === "Processing" ? "selected" : ""}>Processing</option>
                            <option value="Shipped" ${order.status === "Shipped" ? "selected" : ""}>Shipped</option>
                            <option value="Delivered" ${order.status === "Delivered" ? "selected" : ""}>Delivered</option>
                            ${canCancel ? `<option value="Cancelled">Cancelled (Restores Stock)</option>` : ""}
                        </select>
                    </div>
                    <button type="button" class="btn btn-primary" onclick="updateStatusFromDetail(${order.id})">Update Status</button>
                </div>
            `
                    : `<div class="alert-banner warning"><span>This order has been cancelled and its stock was restored.</span></div>`
            }
        `;

        footer.innerHTML = `
            ${canCancel ? `<button type="button" class="btn btn-danger" onclick="handleCancelOrder(${order.id}, true)">Cancel Order</button>` : ""}
            <button type="button" class="btn btn-secondary" onclick="closeOrderDetailModal(); openOrderModal(${order.id});">Edit Order</button>
            <button type="button" class="btn btn-secondary" onclick="closeOrderDetailModal()">Close</button>
        `;
    } catch (err) {
        body.innerHTML = `<div class="alert-banner error">${escapeHtml(err.message)}</div>`;
    }
}

function closeOrderDetailModal() {
    document.getElementById("orderDetailBackdrop").classList.remove("open");
}

async function updateStatusFromDetail(orderId) {
    const newStatus = document.getElementById("detailStatusSelect").value;
    try {
        await apiRequest(`/orders/${orderId}/status`, {
            method: "PATCH",
            body: JSON.stringify({ status: newStatus }),
        });
        showToast(`Order #${orderId} marked as ${newStatus}.`, "success");
        await viewOrderDetails(orderId);
        await loadOrders();
    } catch (err) {
        showToast(err.message, "error", 5500);
    }
}

async function handleCancelOrder(orderId, refreshDetailModal = false) {
    const confirmed = await confirmDialog({
        title: "Cancel Order",
        message: `Cancel Order #${orderId}? Ordered quantities will be restored back to product inventory.`,
        confirmText: "Yes, Cancel Order",
        danger: true,
    });
    if (!confirmed) return;

    try {
        await apiRequest(`/orders/${orderId}/status`, {
            method: "PATCH",
            body: JSON.stringify({ status: "Cancelled" }),
        });
        showToast(`Order #${orderId} cancelled and inventory restored.`, "success");
        if (refreshDetailModal) {
            await viewOrderDetails(orderId);
        }
        await loadOrders();
    } catch (err) {
        showToast(err.message, "error", 5500);
    }
}

async function handleDeleteOrder(orderId) {
    const order = ordersCache.find((o) => o.id === orderId);
    const activeNote =
        order && ["Pending", "Processing", "Shipped"].includes(order.status)
            ? " Inventory for its items will be restored."
            : "";

    const confirmed = await confirmDialog({
        title: "Delete Order",
        message: `Permanently delete Order #${orderId}?${activeNote}`,
        confirmText: "Delete Order",
        danger: true,
    });
    if (!confirmed) return;

    try {
        await apiRequest(`/orders/${orderId}`, { method: "DELETE" });
        showToast(`Order #${orderId} deleted.`, "success");
        await loadOrders();
    } catch (err) {
        showToast(err.message, "error", 5500);
    }
}

document.addEventListener("DOMContentLoaded", async () => {
    document.getElementById("createOrderBtn").addEventListener("click", () => openOrderModal());
    document.getElementById("closeOrderModal").addEventListener("click", closeOrderModal);
    document.getElementById("cancelOrderBtn").addEventListener("click", closeOrderModal);
    document.getElementById("orderForm").addEventListener("submit", saveOrder);
    document.getElementById("addOrderItemRowBtn").addEventListener("click", () => addOrderItemRow());

    document.getElementById("closeOrderDetailModal").addEventListener("click", closeOrderDetailModal);
    document.getElementById("closeOrderDetailFooterBtn").addEventListener("click", closeOrderDetailModal);

    document.getElementById("searchOrderInput").addEventListener("input", debounce(loadOrders, 280));
    document.getElementById("statusFilter").addEventListener("change", loadOrders);
    document.getElementById("dateFromFilter").addEventListener("change", loadOrders);
    document.getElementById("dateToFilter").addEventListener("change", loadOrders);
    document.getElementById("clearOrderFiltersBtn").addEventListener("click", () => {
        document.getElementById("searchOrderInput").value = "";
        document.getElementById("statusFilter").value = "";
        document.getElementById("dateFromFilter").value = "";
        document.getElementById("dateToFilter").value = "";
        loadOrders();
    });

    await loadOrders();

    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get("action") === "new") {
        openOrderModal();
    } else if (urlParams.get("view")) {
        viewOrderDetails(Number(urlParams.get("view")));
    }
});
