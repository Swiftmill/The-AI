"""Tkinter UI for the local Dexter assistant."""
from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser
from pathlib import Path

from core.agent import LocalAgent
from core.index import LocalIndex
from core.memory import MemoryStore
from .theme import apply_dark_theme


class ChatApp(tk.Tk):
    def __init__(self, agent: LocalAgent, index: LocalIndex, memory: MemoryStore):
        super().__init__()
        self.agent = agent
        self.index = index
        self.memory = memory
        self.title("Dexter - My Local AI")
        self.geometry("960x640")
        apply_dark_theme(self)

        self.allow_web = tk.BooleanVar(value=False)

        self._build_layout()
        self._refresh_memory()

    def _build_layout(self) -> None:
        main = ttk.Frame(self)
        main.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        conversation_frame = ttk.LabelFrame(main, text="Conversation")
        conversation_frame.pack(fill=tk.BOTH, expand=True)
        self.conversation = tk.Text(conversation_frame, height=16, wrap=tk.WORD, state=tk.DISABLED)
        self.conversation.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        controls = ttk.Frame(main)
        controls.pack(fill=tk.X, pady=8)
        self.entry = ttk.Entry(controls)
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.entry.bind("<Return>", lambda event: self._on_send())
        send_btn = ttk.Button(controls, text="Envoyer", command=self._on_send)
        send_btn.pack(side=tk.LEFT)

        options = ttk.Frame(main)
        options.pack(fill=tk.X)
        ttk.Checkbutton(options, text="Autoriser web", variable=self.allow_web).pack(side=tk.LEFT)
        ingest_btn = ttk.Button(options, text="Ingestion fichier", command=self._ingest_file)
        ingest_btn.pack(side=tk.LEFT, padx=8)
        self.confidence_label = ttk.Label(options, text="Confiance: --")
        self.confidence_label.pack(side=tk.RIGHT)

        bottom = ttk.Frame(main)
        bottom.pack(fill=tk.BOTH, expand=True, pady=(12, 0))

        sources_frame = ttk.LabelFrame(bottom, text="Sources")
        sources_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.sources_list = tk.Listbox(sources_frame, activestyle=tk.NONE)
        self.sources_list.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        self.sources_list.bind("<Double-1>", self._open_source)
        self.source_lookup = []

        memory_frame = ttk.LabelFrame(bottom, text="Mémoire")
        memory_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        self.memory_text = tk.Text(memory_frame, wrap=tk.WORD, height=12)
        self.memory_text.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        self.memory_text.configure(state=tk.DISABLED)

    def _append_conversation(self, speaker: str, message: str) -> None:
        self.conversation.configure(state=tk.NORMAL)
        self.conversation.insert(tk.END, f"{speaker}: {message}\n")
        self.conversation.see(tk.END)
        self.conversation.configure(state=tk.DISABLED)

    def _on_send(self) -> None:
        prompt = self.entry.get().strip()
        if not prompt:
            return
        self.entry.delete(0, tk.END)
        self._append_conversation("Vous", prompt)
        response = self.agent.ask(prompt, allow_web=self.allow_web.get())
        answer = response.get("answer", "")
        self._append_conversation("Dexter", answer)
        confidence = response.get("confidence", 0.0)
        self.confidence_label.configure(text=f"Confiance: {confidence:.2f}")
        self._populate_sources(response.get("sources", []))
        self._refresh_memory()

    def _populate_sources(self, sources):
        self.sources_list.delete(0, tk.END)
        self.source_lookup = []
        for entry in sources:
            label = entry.get("label", "source")
            url = entry.get("url", "")
            score = entry.get("score", "")
            self.sources_list.insert(tk.END, f"{label} ({score})")
            self.source_lookup.append(url)

    def _open_source(self, event):
        index = self.sources_list.curselection()
        if not index:
            return
        url = self.source_lookup[index[0]]
        if url:
            webbrowser.open(url)

    def _ingest_file(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Choisir un fichier",
            filetypes=[("Text", "*.txt"), ("PDF", "*.pdf"), ("All", "*.*")],
        )
        if not file_path:
            return
        path = Path(file_path)
        text = self._read_file(path)
        if not text:
            messagebox.showwarning("Ingestion", "Impossible de lire le fichier.")
            return
        title = path.stem
        self.index.add_document(title=title, url=str(path), text=text, persist=True)
        self._append_conversation("Système", f"Fichier '{title}' ingéré.")

    def _read_file(self, path: Path) -> str:
        if path.suffix.lower() == ".txt":
            return path.read_text(encoding="utf-8", errors="ignore")
        if path.suffix.lower() == ".pdf":
            data = path.read_bytes()
            return " ".join(chunk.decode("latin-1", errors="ignore") for chunk in [data])
        return path.read_text(encoding="utf-8", errors="ignore")

    def _refresh_memory(self) -> None:
        notes = self.memory.notes()
        self.memory_text.configure(state=tk.NORMAL)
        self.memory_text.delete("1.0", tk.END)
        if notes:
            for key, value in notes.items():
                self.memory_text.insert(tk.END, f"{key}: {value}\n")
        else:
            self.memory_text.insert(tk.END, "(Aucune note)")
        self.memory_text.configure(state=tk.DISABLED)


def launch_ui(agent: LocalAgent, index: LocalIndex, memory: MemoryStore) -> None:
    app = ChatApp(agent, index, memory)
    app.mainloop()
