// Local, keyboard-friendly ordering. Persist first; only then change the UI.
const status = document.getElementById("order-status");
const token = document.getElementById("order-csrf").value;
let saving = false;
for (const group of document.querySelectorAll("[data-order-url]")) {
    group.addEventListener("click", async event => {
        const button = event.target.closest("button[data-move]");
        if (!button || saving) return;
        const items = Array.from(group.children).filter(item => item.dataset.id);
        const item = button.closest("[data-id]");
        const index = items.indexOf(item);
        const target = index + Number(button.dataset.move);
        if (index < 0 || target < 0 || target >= items.length) return;
        [items[index], items[target]] = [items[target], items[index]];
        const payload = Object.fromEntries(items.map((row, pos) => [row.dataset.id, pos]));
        saving = true;
        status.textContent = "Saving order…";
        try {
            const response = await fetch(group.dataset.orderUrl, {
                method: "POST",
                headers: {"Content-Type": "application/json", "X-CSRFToken": token},
                body: JSON.stringify(payload)
            });
            if (!response.ok || (await response.json()).saved !== "OK") throw Error();
            items.forEach((row, pos) => {
                group.appendChild(row);
                const label = row.querySelector(".order");
                if (label) {
                    label.textContent = pos + 1;
                    if (row.classList.contains("selected")) {
                        document.getElementById("active-module-order").textContent = pos + 1;
                    }
                }
            });
            status.textContent = "Order saved.";
            button.focus();
        } catch {
            status.textContent = "Order not saved. Please reload and try again.";
        } finally {
            saving = false;
        }
    });
}
