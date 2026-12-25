const API_URL = "/api/products";

const productForm = document.getElementById("productForm");
const productTable = document.getElementById("productTable");
const message = document.getElementById("message");

let products = [];

async function apiRequest(url, options = {}) {
    const response = await fetch(url, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...options.headers
        }
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.error || "Something went wrong");
    }

    return data;
}

function showMessage(text, isError = false) {
    message.textContent = text;
    message.style.color = isError ? "#dc2626" : "#15803d";

    setTimeout(() => {
        message.textContent = "";
    }, 3000);
}

async function loadProducts() {
    try {
        products = await apiRequest(API_URL);
        renderProducts();
        updateDashboard();
    } catch (error) {
        showMessage(error.message, true);
    }
}

function renderProducts() {
    productTable.innerHTML = "";

    if (products.length === 0) {
        productTable.innerHTML =
            '<tr><td colspan="8">No products found</td></tr>';
        return;
    }

    products.forEach(product => {
        const lowStock = product.quantity <= product.reorder_level;

        const row = document.createElement("tr");

        const values = [
            product.id,
            product.name,
            product.sku,
            product.category,
            product.quantity,
            `₹${Number(product.price).toFixed(2)}`
        ];

        values.forEach(value => {
            const cell = document.createElement("td");
            cell.textContent = value;
            row.appendChild(cell);
        });

        const statusCell = document.createElement("td");
        const status = document.createElement("span");

        status.className = `status ${lowStock ? "low-stock" : "in-stock"}`;
        status.textContent = lowStock ? "Low Stock" : "In Stock";

        statusCell.appendChild(status);
        row.appendChild(statusCell);

        const actionCell = document.createElement("td");

        const editButton = document.createElement("button");
        editButton.textContent = "Edit";
        editButton.className = "action-btn edit-btn";
        editButton.addEventListener("click", () => editProduct(product));

        const deleteButton = document.createElement("button");
        deleteButton.textContent = "Delete";
        deleteButton.className = "action-btn delete-btn";
        deleteButton.addEventListener("click", () => deleteProduct(product.id));

        actionCell.append(editButton, deleteButton);
        row.appendChild(actionCell);

        productTable.appendChild(row);
    });
}

function updateDashboard() {
    const totalProducts = products.length;

    const totalStock = products.reduce(
        (sum, product) => sum + product.quantity, 0
    );

    const lowStock = products.filter(
        product => product.quantity <= product.reorder_level
    ).length;

    const inventoryValue = products.reduce(
        (sum, product) =>
            sum + product.quantity * Number(product.price), 0
    );

    document.getElementById("totalProducts").textContent = totalProducts;
    document.getElementById("totalStock").textContent = totalStock;
    document.getElementById("lowStock").textContent = lowStock;

    document.getElementById("inventoryValue").textContent =
        `₹${inventoryValue.toFixed(2)}`;
}

productForm.addEventListener("submit", async event => {
    event.preventDefault();

    const productId = document.getElementById("productId").value;

    const product = {
        name: document.getElementById("name").value.trim(),
        sku: document.getElementById("sku").value.trim(),
        category: document.getElementById("category").value.trim(),
        quantity: Number(document.getElementById("quantity").value),
        price: Number(document.getElementById("price").value),
        reorder_level: Number(document.getElementById("reorderLevel").value)
    };

    try {
        if (productId) {
            await apiRequest(`${API_URL}/${productId}`, {
                method: "PUT",
                body: JSON.stringify(product)
            });

            showMessage("Product updated successfully");
        } else {
            await apiRequest(API_URL, {
                method: "POST",
                body: JSON.stringify(product)
            });

            showMessage("Product added successfully");
        }

        resetForm();
        await loadProducts();

    } catch (error) {
        showMessage(error.message, true);
    }
});

function editProduct(product) {
    document.getElementById("productId").value = product.id;
    document.getElementById("name").value = product.name;
    document.getElementById("sku").value = product.sku;
    document.getElementById("category").value = product.category;
    document.getElementById("quantity").value = product.quantity;
    document.getElementById("price").value = product.price;
    document.getElementById("reorderLevel").value = product.reorder_level;

    document.getElementById("formTitle").textContent = "Update Product";
    document.getElementById("submitBtn").textContent = "Update Product";
    document.getElementById("cancelEdit").hidden = false;

    window.scrollTo({ top: 0, behavior: "smooth" });
}

async function deleteProduct(id) {
    if (!confirm("Are you sure you want to delete this product?")) {
        return;
    }

    try {
        await apiRequest(`${API_URL}/${id}`, {
            method: "DELETE"
        });

        showMessage("Product deleted successfully");
        await loadProducts();

    } catch (error) {
        showMessage(error.message, true);
    }
}

function resetForm() {
    productForm.reset();

    document.getElementById("productId").value = "";
    document.getElementById("formTitle").textContent = "Add New Product";
    document.getElementById("submitBtn").textContent = "Add Product";
    document.getElementById("cancelEdit").hidden = true;

    document.getElementById("reorderLevel").value = 5;
}

document.getElementById("cancelEdit").addEventListener("click", resetForm);

loadProducts();
