#!/usr/bin/env python3
import tkinter as tk
from tkinter import ttk
import requests, threading, os, io, webbrowser
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image, ImageTk
import urllib.request
from datetime import datetime

PEXELS_KEY = "lHGM8AiXqfFg4dXZA8QNPkWtB3pTVWwcqAuwSv8HA4lyoVIFQG0K3xoO"
UNSPLASH_KEY = "VZSb91P9OFJbAZiiVH9v9GQswOkgFl2Cwt1NqiPGM-o"
SAVE_DIR = os.path.expanduser("~/Pictures/GraceWard")
os.makedirs(SAVE_DIR, exist_ok=True)

BG, CARD, ACCENT, TEXT, SUB = '#060608', '#111116', '#ec4899', '#e2e8f0', '#94a3b8'

class GraceWard:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Grace Ward - The Image Museum")
        self.root.geometry("1300x820")
        self.root.configure(bg=BG)
        self.photos, self.page, self.query = [], 1, ""
        
        # Header
        h = tk.Frame(self.root, bg=BG, pady=10)
        h.pack(fill='x')
        tk.Label(h, text="Grace Ward", font=("Helvetica", 28, "bold"), fg=ACCENT, bg=BG).pack()
        tk.Label(h, text="The Image Museum · Search millions of photos", fg=SUB, bg=BG).pack()
        
        # Search
        sf = tk.Frame(self.root, bg=CARD, padx=15, pady=10)
        sf.pack(fill='x', padx=25, pady=8)
        self.sv = tk.StringVar()
        e = tk.Entry(sf, textvariable=self.sv, font=("Helvetica", 13), bg='#0a0a0f', fg=TEXT, relief='flat', insertbackground=ACCENT)
        e.pack(side='left', fill='x', expand=True, ipady=10, padx=(0,10))
        e.bind('<Return>', lambda ev: self.search())
        tk.Button(sf, text="Search", command=self.search, bg=ACCENT, fg='white', font=("Helvetica", 11, "bold"), padx=20, pady=8, cursor="hand2", relief='flat').pack(side='left')
        tk.Button(sf, text="Load More", command=self.load_more, bg='#8b5cf6', fg='white', font=("Helvetica", 10), padx=15, pady=8, cursor="hand2", relief='flat').pack(side='left', padx=8)
        for txt, q in [("Nature","nature"),("Tech","technology"),("City","city"),("People","people"),("Food","food"),("Art","art")]:
            tk.Button(sf, text=txt, bg='#1a1a25', fg=SUB, font=("Helvetica", 8), padx=8, pady=4, cursor="hand2", relief='flat', command=lambda q=q: (self.sv.set(q), self.search())).pack(side='right', padx=2)
        
        # Gallery
        gf = tk.Frame(self.root, bg=BG)
        gf.pack(fill='both', expand=True, padx=25, pady=5)
        self.canvas = tk.Canvas(gf, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(gf, orient='vertical', command=self.canvas.yview)
        self.gallery = tk.Frame(self.canvas, bg=BG)
        self.gallery.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0,0), window=self.gallery, anchor="nw")
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')
        
        def _scroll(event):
            if event.num == 4 or event.delta > 0: self.canvas.yview_scroll(-3, "units")
            elif event.num == 5 or event.delta < 0: self.canvas.yview_scroll(3, "units")
        self.canvas.bind("<MouseWheel>", _scroll)
        self.canvas.bind("<Button-4>", _scroll)
        self.canvas.bind("<Button-5>", _scroll)
        self.gallery.bind("<MouseWheel>", _scroll)
        self.gallery.bind("<Button-4>", _scroll)
        self.gallery.bind("<Button-5>", _scroll)
        
        # Preview
        self.preview = tk.Frame(self.root, bg=CARD, height=120)
        self.preview_lbl = tk.Label(self.preview, text="Click any image to preview & download", fg=SUB, bg=CARD, font=("Helvetica", 11))
        self.preview_lbl.pack(pady=20)
        
        # Footer
        f = tk.Frame(self.root, bg=CARD, padx=20, pady=10)
        f.pack(fill='x')
        tk.Label(f, text="Grace Ward - The Image Museum", fg=SUB, bg=CARD, font=("Helvetica", 9, "bold")).pack(side='left')
        self.status = tk.Label(f, text="Ready", fg="#22c55e", bg=CARD, font=("Helvetica", 9))
        self.status.pack(side='left', padx=20)
        for txt, cmd, clr in [("Portfolio","https://vinnius-portfolio-4bcd.vercel.app/",ACCENT),("Contact","mailto:techglobal824@gmail.com","#14b8a6"),("GitHub","https://github.com/Vinnias-3",SUB)]:
            tk.Button(f, text=txt, fg=clr, bg=CARD, font=("Helvetica", 9, "bold"), cursor="hand2", relief='flat', command=lambda u=cmd: webbrowser.open(u)).pack(side='right', padx=8)
        
        self.search("nature")
    
    def search(self, q=None):
        if q: self.query = q
        elif self.sv.get(): self.query = self.sv.get()
        if not self.query.strip(): return
        self.page = 1; self.photos = []
        for w in self.gallery.winfo_children(): w.destroy()
        self.status.config(text=f"Searching: {self.query}...", fg="#f59e0b")
        threading.Thread(target=self._fetch, daemon=True).start()
    
    def load_more(self):
        if not self.query: return
        self.page += 1
        self.status.config(text=f"Loading page {self.page}...", fg="#f59e0b")
        threading.Thread(target=self._fetch, daemon=True).start()
    
    def _fetch_pexels(self, q):
        p = []
        try:
            r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": PEXELS_KEY}, params={"query": q, "per_page": 20, "page": self.page}, timeout=5)
            for x in r.json().get("photos",[]):
                p.append({"t": x["src"]["medium"], "f": x["src"]["large"], "s": "Pexels", "ph": x["photographer"], "u": x["url"]})
        except: pass
        return p
    def _fetch_unsplash(self, q):
        p = []
        try:
            r = requests.get("https://api.unsplash.com/search/photos", headers={"Authorization": f"Client-ID {UNSPLASH_KEY}"}, params={"query": q, "per_page": 20, "page": self.page}, timeout=5)
            for x in r.json().get("results",[]):
                p.append({"t": x["urls"]["small"], "f": x["urls"]["regular"], "s": "Unsplash", "ph": x["user"]["name"], "u": x["links"]["html"]})
        except: pass
        return p
    def _fetch_picsum(self, q):
        p = []
        for i in range(10):
            rid = hash(f"{q}{i}") % 1000
            u = f"https://picsum.photos/seed/{q}{rid}/400/300"
            p.append({"t": u, "f": f"https://picsum.photos/seed/{q}{rid}/800/600", "s": "Picsum", "ph": "Lorem Picsum", "u": u})
        return p
    def _fetch_nasa(self, q):
        p = []
        try:
            r = requests.get("https://images-api.nasa.gov/search", params={"q": q, "media_type": "image"}, timeout=5)
            for item in r.json().get("collection",{}).get("items",[])[:10]:
                for link in item.get("links",[]):
                    if link.get("render")=="image":
                        p.append({"t": link["href"], "f": link["href"], "s": "NASA", "ph": "NASA", "u": link["href"]})
        except: pass
        return p
    
    def _fetch(self):
        q = self.query; all_p = []
        with ThreadPoolExecutor(max_workers=4) as ex:
            fs = {ex.submit(f, q): n for f, n in [(self._fetch_pexels,"P"),(self._fetch_unsplash,"U"),(self._fetch_picsum,"L"),(self._fetch_nasa,"N")]}
            for fu in as_completed(fs):
                try: all_p.extend(fu.result())
                except: pass
        if all_p: self.photos.extend(all_p)
        self.root.after(0, self._show)
    
    def _show(self):
        self.status.config(text=f"{len(self.photos)} images · {self.query}", fg="#22c55e")
        for w in self.gallery.winfo_children(): w.destroy()
        c, r = 0, 0
        for i, p in enumerate(self.photos[-80:]):
            if i % 5 == 0: c = 0; r += 1
            card = tk.Frame(self.gallery, bg=CARD, padx=2, pady=2)
            card.grid(row=r, column=c, padx=3, pady=3)
            try:
                d = urllib.request.urlopen(p["t"], timeout=4).read()
                img = Image.open(io.BytesIO(d)); img.thumbnail((200,200))
                pi = ImageTk.PhotoImage(img)
                lb = tk.Label(card, image=pi, bg='#0a0a0f', cursor="hand2")
                lb.image = pi; lb.pack()
                lb.bind("<Button-1>", lambda e, ph=p: self._preview(ph))
                tk.Label(card, text=p["s"], fg=SUB, bg=CARD, font=("Helvetica",7)).pack()
            except: pass
            c += 1
    
    def _preview(self, p):
        self.preview.pack(fill='x', padx=25, pady=5)
        for w in self.preview.winfo_children(): w.destroy()
        pr = tk.Frame(self.preview, bg=CARD); pr.pack(fill='x', pady=8)
        try:
            d = urllib.request.urlopen(p["t"], timeout=4).read()
            img = Image.open(io.BytesIO(d)); img.thumbnail((100,100))
            pi = ImageTk.PhotoImage(img)
            lb = tk.Label(pr, image=pi, bg=CARD); lb.image = pi; lb.pack(side='left', padx=10, pady=10)
        except: pass
        inf = tk.Frame(pr, bg=CARD); inf.pack(side='left', padx=10, pady=10)
        tk.Label(inf, text=f"{p.get('ph','Unknown')}", fg=TEXT, bg=CARD, font=("Helvetica",11,"bold")).pack(anchor='w')
        tk.Label(inf, text=f"Source: {p['s']}", fg=SUB, bg=CARD, font=("Helvetica",9)).pack(anchor='w')
        bt = tk.Frame(pr, bg=CARD); bt.pack(side='right', padx=15)
        tk.Button(bt, text="Download", bg=ACCENT, fg='white', font=("Helvetica",11,"bold"), padx=20, pady=8, cursor="hand2", relief='flat', command=lambda: self._save(p)).pack(pady=3)
        tk.Button(bt, text="Open Folder", bg='#1a1a25', fg=TEXT, font=("Helvetica",9), padx=15, pady=5, cursor="hand2", relief='flat', command=lambda: os.system(f"xdg-open '{SAVE_DIR}'")).pack(pady=2)
    
    def _save(self, p):
        try:
            fn = f"GraceWard_{p['s']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            fp = os.path.join(SAVE_DIR, fn)
            urllib.request.urlretrieve(p["f"], fp)
            self.status.config(text=f"Saved: {fn}", fg="#22c55e")
        except Exception as e:
            self.status.config(text=f"Failed: {e}", fg="#dc2626")
    
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    GraceWard().run()
