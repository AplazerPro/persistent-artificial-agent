"""Inventory 001: slot-based item stacks and quantity accounting."""
from __future__ import annotations
from typing import Any

class InventoryError(ValueError):
    pass

STACK_LIMIT = 99

def count_items(inventory: list[dict[str, Any]], item: str) -> int:
    return sum(int(stack.get("quantity", 0)) for stack in inventory if stack.get("item") == item)

def add_item(inventory: list[dict[str, Any]], capacity: int, item: str, quantity: int = 1) -> int:
    if not isinstance(item, str) or not item or not isinstance(quantity, int) or isinstance(quantity, bool) or quantity < 1:
        raise InventoryError("Item and positive integer quantity are required.")
    if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 0:
        raise InventoryError("Capacity must be a non-negative integer.")
    remaining = quantity
    for stack in inventory:
        if stack["item"] == item and stack["quantity"] < STACK_LIMIT:
            add = min(remaining, STACK_LIMIT - stack["quantity"])
            stack["quantity"] += add
            remaining -= add
            if remaining == 0:
                return quantity
    while remaining and len(inventory) < capacity:
        add = min(remaining, STACK_LIMIT)
        inventory.append({"item": item, "quantity": add})
        remaining -= add
    return quantity - remaining

def remove_item(inventory: list[dict[str, Any]], item: str, quantity: int = 1) -> bool:
    if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity < 1:
        raise InventoryError("Quantity must be a positive integer.")
    if count_items(inventory, item) < quantity:
        return False
    remaining = quantity
    for stack in list(inventory):
        if stack["item"] != item:
            continue
        take = min(remaining, stack["quantity"])
        stack["quantity"] -= take
        remaining -= take
        if stack["quantity"] == 0:
            inventory.remove(stack)
        if remaining == 0:
            break
    return True

def inventory_snapshot(inventory: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [dict(stack) for stack in inventory]
