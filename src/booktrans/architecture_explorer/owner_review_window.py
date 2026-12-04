"""Desktop entry point for local human confirmation of one prepared review batch."""

from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import ttk
from typing import Any

from .batch_review import render_batch_checklist
from .generator import ExplorerInputError
from .owner_review import read_owner_review_confirmation, submit_owner_review_confirmation


_RESULTS = {"批准": "APPROVED", "拒绝": "REJECTED", "暂缓": "DEFERRED"}


def show_owner_review(repository: Path, request: dict[str, Any], target: Path) -> None:
    batch = request["batch"]
    root = tk.Tk()
    root.title("Architecture Explorer · 本地人工确认")
    root.geometry("1080x710")
    root.minsize(660, 450)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(1, weight=1)

    header = ttk.Frame(root, padding=(16, 14, 16, 6))
    header.grid(row=0, column=0, sticky="ew")
    ttk.Label(header, text=f"审核并发布 · {request['project_id']}", font=("Microsoft YaHei UI", 16, "bold")).pack(anchor="w")
    ttk.Label(header, text=f"受审版本  {request['source']['revision'][:12]}").pack(anchor="w", pady=(4, 0))
    ttk.Label(header, text=f"发布位置  {request['publish_target']}", wraplength=620).pack(anchor="w", pady=(4, 0))

    tabs = ttk.Notebook(root)
    tabs.grid(row=1, column=0, sticky="nsew", padx=16, pady=(4, 6))
    material = ttk.Frame(tabs)
    tabs.add(material, text="待审材料")
    material.columnconfigure(0, weight=1)
    material.rowconfigure(0, weight=1)
    text = tk.Text(material, wrap="word", font=("Microsoft YaHei UI", 11), padx=12, pady=8)
    scrollbar = ttk.Scrollbar(material, command=text.yview)
    text.configure(yscrollcommand=scrollbar.set)
    text.grid(row=0, column=0, sticky="nsew")
    scrollbar.grid(row=0, column=1, sticky="ns")
    text.tag_configure("heading", font=("Microsoft YaHei UI", 12, "bold"), spacing1=6)
    for line in render_batch_checklist(batch, local_submission=True).splitlines():
        heading = line.startswith("#")
        display = (line.lstrip("# ") if heading else line).replace("**", "").replace("`", "")
        text.insert("end", display + "\n", ("heading",) if heading else ())
    text.configure(state="disabled")

    decision_page = ttk.Frame(tabs, padding=12)
    tabs.add(decision_page, text="逐对象决定")
    table = tk.Canvas(decision_page, highlightthickness=0)
    decision_scroll = ttk.Scrollbar(decision_page, command=table.yview)
    table.configure(yscrollcommand=decision_scroll.set)
    table.pack(side="left", fill="both", expand=True)
    decision_scroll.pack(side="right", fill="y")
    fields = ttk.Frame(table)
    content = table.create_window((0, 0), window=fields, anchor="nw")
    table.bind("<Configure>", lambda event: table.itemconfigure(content, width=event.width))
    fields.bind("<Configure>", lambda event: table.configure(scrollregion=table.bbox("all")))
    fields.columnconfigure(1, weight=1)
    ttk.Label(fields, text="逐项选择决定，并在右侧填写理由。", wraplength=580).grid(
        row=0, column=0, columnspan=2, sticky="w", pady=(0, 6),
    )

    footer = ttk.Frame(root, padding=(16, 4, 16, 14))
    footer.grid(row=2, column=0, sticky="ew")
    footer.columnconfigure(0, weight=1)
    status = tk.StringVar()
    ttk.Label(footer, textvariable=status, wraplength=445).grid(row=0, column=0, sticky="w")
    submit = ttk.Button(footer, text="提交决定并发布")
    submit.grid(row=0, column=1, sticky="e")
    saved = read_owner_review_confirmation(target, request) if target.exists() else None
    entries = {}
    inverse = {code: label for label, code in _RESULTS.items()}
    for row, (key, item) in enumerate(batch["objects"].items(), start=1):
        name = item["analysis"]["display_name"]
        # The type and stable identity disambiguate objects with the same display name.
        ttk.Label(fields, text=name, font=("Microsoft YaHei UI", 11, "bold")).grid(
            row=row * 3, column=0, columnspan=2, sticky="w", pady=(8, 1),
        )
        ttk.Label(fields, text=key, wraplength=550).grid(row=row * 3 + 1, column=0, columnspan=2, sticky="w")
        prior = saved["decisions"][key] if saved else None
        choice = tk.StringVar(value=inverse[prior["result"]] if prior else "")
        reason = tk.StringVar(value=prior["reason"] if prior else "")
        menu = ttk.Combobox(fields, textvariable=choice, values=tuple(_RESULTS), state="readonly", width=8)
        menu.grid(row=row * 3 + 2, column=0, sticky="w", padx=(0, 8), pady=(3, 8))
        entry = ttk.Entry(fields, textvariable=reason)
        entry.grid(row=row * 3 + 2, column=1, sticky="ew", pady=(3, 8))
        entries[key] = choice, reason, menu, entry

    def completed() -> None:
        tabs.select(decision_page)
        for _, _, menu, entry in entries.values():
            menu.configure(state="disabled")
            entry.configure(state="readonly")
        submit.configure(state="disabled")
        status.set("已保存本地人工确认，已授权后续导入及发布。")

    def progress(*_args: Any) -> None:
        count = sum(choice.get() in _RESULTS and bool(reason.get().strip()) for choice, reason, _, _ in entries.values())
        submit.configure(state="normal" if count == len(entries) else "disabled")
        status.set(f"已填写 {count} / {len(entries)} 项。批准覆盖该对象完整审核范围。")

    def publish() -> None:
        decisions = {}
        for key, (choice, reason, _, _) in entries.items():
            if choice.get() not in _RESULTS or not reason.get().strip():
                progress()
                return
            result = _RESULTS[choice.get()]
            decision = {"result": result, "reason": reason.get().strip()}
            if result == "APPROVED":
                decision["scope"] = "FULL_PACKET"
            decisions[key] = decision

        submit.configure(state="disabled")
        try:
            submit_owner_review_confirmation(repository, request, decisions, target)
        except (OSError, ExplorerInputError) as error:
            submit.configure(state="normal")
            status.set(f"未能提交。{error}")
            return
        completed()

    submit.configure(command=publish)
    if saved:
        completed()
    else:
        for choice, reason, _, _ in entries.values():
            choice.trace_add("write", progress)
            reason.trace_add("write", progress)
        progress()
    root.mainloop()
