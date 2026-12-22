"""Shared read-only model and LoRA inventory for GENESIS workflows."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from .lora_inventory_details import inventory_lora_details


@dataclass(frozen=True)
class AssetRecord:
    kind: str
    name: str
    source: str


def unavailable_local_assets(prompt, roots):
    """Report demonstrably broken local loader files, without loading tensors.

    Unknown/custom search roots remain ComfyUI's responsibility. A working
    copy in any configured root takes precedence over a broken alias.
    """
    folders = {
        "unet_name": ("diffusion_models", "unet"),
        "clip_name": ("text_encoders", "clip"),
        "clip_name1": ("text_encoders", "clip"),
        "clip_name2": ("text_encoders", "clip"),
        "ckpt_name": ("checkpoints",),
        "vae_name": ("vae",),
        "lora_name": ("loras",),
        "control_net_name": ("controlnet",),
    }
    issues = []
    for node_id, node in prompt.items():
        for key, name in node.get("inputs", {}).items():
            if key not in folders or not isinstance(name, str):
                continue
            relative = Path(name)
            if relative.is_absolute() or ".." in relative.parts:
                continue
            candidates = [
                Path(root) / folder / relative
                for root in roots for folder in folders[key]
            ]
            known = []
            usable = False
            for path in candidates:
                try:
                    if path.is_file() and path.stat().st_size > 0:
                        with path.open("rb") as handle:
                            usable = bool(handle.read(1))
                        if usable:
                            break
                    if path.is_symlink() or path.exists():
                        known.append(str(path))
                except OSError:
                    known.append(str(path))
            if known and not usable:
                issues.append(f"Node {node_id}: {name} is unreadable, empty, or has a broken link ({known[0]}). Check its storage mount.")
    return issues


def inventory_records(inventory):
    """Normalize ComfyUI inventory names without opening or interpreting assets."""
    groups = (
        ("Model", "diffusion_models"),
        ("Checkpoint", "checkpoints"),
        ("LoRA", "loras"),
        ("VAE", "vaes"),
        ("Text encoder", "clip"),
    )
    records, seen = [], set()
    for kind, key in groups:
        values = inventory.get(key, []) if isinstance(inventory, dict) else []
        for value in values if isinstance(values, (list, tuple, set)) else ():
            name = str(value).strip()
            identity = (kind.casefold(), name.casefold())
            if name and identity not in seen:
                seen.add(identity)
                records.append(AssetRecord(kind, name, key))
    return sorted(records, key=lambda record: (record.kind.casefold(), record.name.casefold()))


class AssetInventoryView(ttk.Frame):
    def __init__(self, parent, inventory=None, lora_roots=()):
        super().__init__(parent)
        self.records = inventory_records(inventory or {})
        self.lora_roots = tuple(lora_roots)
        self.search = tk.StringVar()
        self.kind = tk.StringVar(value="All assets")

        controls = ttk.Frame(self)
        controls.pack(fill="x", pady=(0, 8))
        ttk.Label(controls, text="Search").pack(side="left")
        entry = ttk.Entry(controls, textvariable=self.search)
        entry.pack(side="left", fill="x", expand=True, padx=7)
        self.kind_menu = ttk.Combobox(
            controls,
            textvariable=self.kind,
            state="readonly",
            width=18,
        )
        self.kind_menu.pack(side="left")

        self.tree = ttk.Treeview(
            self,
            columns=("kind", "name"),
            show="headings",
            height=18,
        )
        self.tree.heading("kind", text="Type")
        self.tree.heading("name", text="Asset name")
        self.tree.column("kind", width=120, stretch=False)
        self.tree.column("name", width=620, stretch=True)
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.show_details)
        self.details = ttk.Label(self, wraplength=800, justify="left")
        self.details.pack(fill="x", pady=(7, 0))
        self.status = ttk.Label(self)
        self.status.pack(fill="x", pady=(7, 0))

        kinds = sorted({record.kind for record in self.records}, key=str.casefold)
        self.kind_menu.configure(values=["All assets", *kinds])
        self.search.trace_add("write", lambda *_: self.refresh())
        self.kind_menu.bind("<<ComboboxSelected>>", lambda _: self.refresh())
        self.refresh()

    def show_details(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            return
        index = int(selection[0])
        if index >= len(self.visible_records):
            return
        record = self.visible_records[index]
        if record.kind != "LoRA":
            self.details.configure(text="")
            return
        entry = inventory_lora_details(record.name, self.lora_roots)
        self.details.configure(text=(
            f"Family: {entry['registered_family'] or 'Unknown'} · "
            f"Trigger hints: {', '.join(entry['triggers']) or 'Not recorded'}\n"
            f"{entry['help'] or 'No description recorded.'} · Hints do not authorize loading."
        ))

    def refresh(self):
        query = self.search.get().strip().casefold()
        selected_kind = self.kind.get()
        visible = [
            record for record in self.records
            if (selected_kind == "All assets" or record.kind == selected_kind)
            and (not query or query in record.name.casefold())
        ]
        self.visible_records = visible
        self.details.configure(text="Select a LoRA to see catalogue hints.")
        children = self.tree.get_children()
        if children:
            self.tree.delete(*children)
        for index, record in enumerate(visible):
            self.tree.insert("", "end", iid=str(index), values=(record.kind, record.name))
        self.status.configure(
            text=f"{len(visible)} of {len(self.records)} assets · names only · read-only"
        )


def open_asset_inventory(parent, inventory, lora_roots=()):
    win = tk.Toplevel(parent)
    win.title("GENESIS · Models & LoRAs")
    win.geometry("900x650")
    win.minsize(680, 440)
    win.transient(parent.winfo_toplevel())
    view = AssetInventoryView(win, inventory, lora_roots)
    view.pack(fill="both", expand=True, padx=12, pady=12)
    ttk.Button(win, text="Close", command=win.destroy).pack(pady=(0, 12))
    win.bind("<Escape>", lambda _: win.destroy())
    return win
