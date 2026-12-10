async function loadDashboard() {
    const errorBox = document.getElementById("dashboardError");
    const recentContainer = document.getElementById("recentOrdersContainer");
    const lowStockContainer = document.getElementById("lowStockContainer");
    const refreshBtn = document.getElementById("refreshDashboardBtn");

    errorBox.innerHTML = "";
    refreshBtn.disabled = true;
    refreshBtn.textContent = "Refreshing...";

    recentContainer.innerHTML = `
        <div class="loading-state">
            <div class="spinner"></div>
            <span>Loading recent orders...</span>
        </div>
    `;
    lowStockContainer.innerHTML = `
        <div class="loading-state">
            <div class="spinner"></div>
            <span>Checking stock levels...</span>
        </div>
    `;

    try {
        const [stats, recentOrders, lowStockProducts] = await Promise.all([
            apiRequest("/dashboard/stats"),
            apiRequest("/dashboard/recent-orders?limit=6"),
            apiRequest("/dashboard/low-stock?limit=8"),
        ]);

        renderStats(stats);
        renderRecentOrders(recentOrders);
        renderLowStockProducts(lowStockProducts, stats.low_stock_threshold);
    } catch (err) {
        errorBox.innerHTML = `
            <div class="alert-banner error">
                <span>${escapeHtml(err.message)}</span>
                <button type="button" class="btn btn-secondary btn-sm" onclick="loadDashboard()">Retry</button>
            </div>
        `;
        recentContainer.innerHTML = `<div class="empty-state">Unable to load recent orders.</div>`;
        lowStockContainer.innerHTML = `<div class="empty-state">Unable to load low-stock products.</div>`;
        showToast(err.message, "error");
    } finally {
        refreshBtn.disabled = false;
        refreshBtn.textContent = "Refresh";
    }
}

function renderStats(stats) {
    document.getElementById("statTotalProducts").textContent = stats.total_products;
    document.getElementById("statTotalCategories").textContent = stats.total_categories;
    document.getElementById("statTotalInventory").textContent = stats.total_inventory_quantity;
    document.getElementById("statTotalOrders").textContent = stats.total_orders;
    document.getElementById("statPendingOrders").textContent = stats.pending_orders;
    document.getElementById("statDeliveredOrders").textContent = stats.delivered_orders;
    document.getElementById("statLowStockCount").textContent = stats.low_stock_count;
    document.getElementById("statTotalRevenue").textContent = formatCurrency(stats.total_revenue);

    document.getElementById("statLowStockMeta").textContent =
        `${stats.low_stock_count} item(s) at or below ${stats.low_stock_threshold} units`;
    document.getElementById("statRevenueMeta").textContent =
        `Processing: ${stats.processing_orders} | Shipped: ${stats.shipped_orders}`;
    document.getElementById("statInProgressMeta").textContent =
        `Processing: ${stats.processing_orders} | Shipped: ${stats.shipped_orders}`;
    document.getElementById("statCancelledMeta").textContent =
        `Cancelled: ${stats.cancelled_orders}`;
    document.getElementById("statThresholdMeta").textContent =
        `Threshold: <= ${stats.low_stock_threshold} units`;
}

function renderRecentOrders(orders) {
    const container = document.getElementById("recentOrdersContainer");
    if (!orders || orders.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <p style="margin:0;">No orders have been placed yet.</p>
                <a href="orders.html?action=new" class="btn btn-primary btn-sm">+ Create First Order</a>
            </div>
        `;
        return;
    }

    const rows = orders
        .map(
            (order) => `
            <tr>
                <td>
                    <a href="orders.html?view=${order.id}" class="cell-primary" style="color:var(--brand-primary);">
                        #${order.id}
                    </a>
                    <div class="cell-secondary">${formatDate(order.created_at)}</div>
                </td>
                <td>
                    <div class="cell-primary">${escapeHtml(order.customer_name)}</div>
                    <div class="cell-secondary">${order.item_count} item(s)</div>
                </td>
                <td>${statusBadge(order.status)}</td>
                <td class="cell-primary">${formatCurrency(order.total_amount)}</td>
                <td>
                    <a href="orders.html?view=${order.id}" class="btn btn-secondary btn-sm">Details</a>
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
                        <th>Order</th>
                        <th>Customer</th>
                        <th>Status</th>
                        <th>Total</th>
                        <th>Action</th>
                    </tr>
                </thead>
                <tbody>${rows}</tbody>
            </table>
        </div>
    `;
}

function renderLowStockProducts(products, threshold) {
    const container = document.getElementById("lowStockContainer");
    if (!products || products.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <p style="margin:0;">All products are well stocked above ${threshold} units.</p>
            </div>
        `;
        return;
    }

    const rows = products
        .map(
            (product) => `
            <tr>
                <td>
                    <div class="cell-primary">${escapeHtml(product.name)}</div>
                    <div class="cell-secondary">${escapeHtml(product.category_name || "Uncategorized")}</div>
                </td>
                <td>${stockBadge(product.stock_quantity, threshold)}</td>
                <td>
                    <a href="products.html?edit=${product.id}" class="btn btn-secondary btn-sm">Restock</a>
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
                        <th>Stock</th>
                        <th>Action</th>
                    </tr>
                </thead>
                <tbody>${rows}</tbody>
            </table>
        </div>
    `;
}

document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("refreshDashboardBtn").addEventListener("click", loadDashboard);
    loadDashboard();
});
