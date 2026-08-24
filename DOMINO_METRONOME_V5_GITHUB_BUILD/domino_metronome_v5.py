import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json, os, threading, time, winsound

APP_DIR = os.path.dirname(os.path.abspath(__file__))
RESOURCE_DIR = getattr(__import__("sys"), "_MEIPASS", APP_DIR)
SOUND_DIR = os.path.join(RESOURCE_DIR, "sounds")
PRESET_FILE = os.path.join(APP_DIR, "songs.json")
SETLIST_FILE = os.path.join(APP_DIR, "setlist.json")

SOUNDS = {
    "Click": "Classic_Click.wav",
    "Accent": "Classic_Click.wav",
    "Soft": "Soft_Click.wav",
    "Wood": "Wood_Block.wav",
    "Digital": "Digital_Click.wav",
    "Ching": "Thai_Ching.wav",
}
CUSTOM_SAMPLES_FILE = os.path.join(APP_DIR, "samples.json")

DEFAULT_PATTERN = {
    "4/4": ["Accent", "Soft", "Click", "Soft"],
    "3/4": ["Accent", "Soft", "Soft"],
    "2/4": ["Accent", "Soft"],
    "6/8": ["Accent", "Soft", "Soft", "Click", "Soft", "Soft"],
}

class DominoV4:
    def __init__(self, root):
        self.root = root
        root.title("DOMINO METRONOME V5 — BAND EDITION")
        root.geometry("1200x800")
        root.minsize(980, 680)
        root.configure(bg="#151719")

        self.running = False
        self.stop_event = threading.Event()
        self.beat = 0
        self.tap_times = []
        self.performance = False
        self.playlist = []
        self.play_index = 0
        self.presets = self.load(PRESET_FILE, {})
        self.custom_samples = self.load(CUSTOM_SAMPLES_FILE, {})
        for k, v in self.custom_samples.items():
            SOUNDS[k] = v
        self.pattern = []
        self.pattern_buttons = []
        self.bpm = tk.IntVar(value=120)
        self.signature = tk.StringVar(value="4/4")
        self.sound = tk.StringVar(value="Click")
        self.countin = tk.StringVar(value="Off")
        self.volume = tk.IntVar(value=80)
        self.song = tk.StringVar(value="My Song")
        self.subdivision = tk.StringVar(value="Quarter")
        self.swing = tk.BooleanVar(value=False)
        self.trainer = False
        self.trainer_step = 5
        self.trainer_bars = 4
        self.trainer_count = 0

        self.build()
        self.root.bind("<space>", lambda e: self.toggle())
        self.root.bind("<Right>", lambda e: self.next_song())
        self.root.bind("<Left>", lambda e: self.prev_song())
        self.root.after(150, self.load_setlist)

    def load(self, path, default):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default

    def save(self, path, obj):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)

    def build(self):
        top = tk.Frame(self.root, bg="#151719")
        top.pack(fill="x", padx=28, pady=16)
        tk.Label(top, text="♩ DOMINO METRONOME", fg="white", bg="#151719",
                 font=("Segoe UI", 18, "bold")).pack(side="left")
        tk.Label(top, text="BAND EDITION • V4", fg="#70e18c", bg="#151719",
                 font=("Segoe UI", 10, "bold")).pack(side="left", padx=12)
        tk.Button(top, text="PERFORMANCE", command=self.performance_mode,
                  bg="#24272a", fg="white", bd=0, padx=16, pady=8).pack(side="right")

        self.body = tk.Frame(self.root, bg="#151719")
        self.body.pack(fill="both", expand=True, padx=28, pady=4)
        self.build_editor()

    def clear_body(self):
        for w in self.body.winfo_children():
            w.destroy()

    def build_editor(self):
        self.clear_body()

        left = tk.Frame(self.body, bg="#151719")
        left.pack(side="left", fill="both", expand=True, padx=(0,10))
        right = tk.Frame(self.body, bg="#1f2225", width=350)
        right.pack(side="right", fill="y", padx=(10,0))
        right.pack_propagate(False)

        tk.Label(left, text="BPM", fg="#aeb4b9", bg="#151719",
                 font=("Segoe UI", 11)).pack(pady=(8,0))
        bpmrow = tk.Frame(left, bg="#151719")
        bpmrow.pack()
        tk.Button(bpmrow, text="−", command=lambda:self.bump(-1), bg="#24272a",
                  fg="white", bd=0, font=("Segoe UI",20), width=3).pack(side="left", padx=10)
        self.bpm_label = tk.Label(bpmrow, text=str(self.bpm.get()), fg="white",
                                  bg="#151719", font=("Segoe UI",78,"bold"), width=5)
        self.bpm_label.pack(side="left")
        tk.Button(bpmrow, text="+", command=lambda:self.bump(1), bg="#24272a",
                  fg="white", bd=0, font=("Segoe UI",20), width=3).pack(side="left", padx=10)

        actions = tk.Frame(left,bg="#151719"); actions.pack(pady=5)
        self.start_btn=tk.Button(actions,text="▶ START",command=self.toggle,bg="#70e18c",
                                 fg="#101512",bd=0,font=("Segoe UI",12,"bold"),width=12,pady=10)
        self.start_btn.pack(side="left",padx=4)
        tk.Button(actions,text="TAP",command=self.tap,bg="#24272a",fg="white",bd=0,
                  width=9,pady=10).pack(side="left",padx=4)
        tk.Button(actions,text="SAVE SONG",command=self.save_song,bg="#24272a",fg="white",
                  bd=0,width=11,pady=10).pack(side="left",padx=4)

        self.beat_label=tk.Label(left,text="●  ○  ○  ○",fg="#70e18c",bg="#151719",
                                 font=("Segoe UI",24))
        self.beat_label.pack(pady=7)
        self.status=tk.Label(left,text="BEAT 1 OF 4",fg="#858c92",bg="#151719",
                             font=("Segoe UI",10)); self.status.pack()

        opts=tk.Frame(left,bg="#202326");opts.pack(fill="x",pady=15)
        self.combo(opts,"METER",["2/4","3/4","4/4","5/4","6/8","7/8","9/8","12/8"],
                   self.signature,0,self.meter_changed)
        self.combo(opts,"SUBDIVISION",["Quarter","8th","16th","Triplet"],
                   self.subdivision,1)
        self.combo(opts,"COUNT-IN",["Off","1 Bar","2 Bars"],self.countin,2)
        self.combo(opts,"SOUND",list(SOUNDS.keys())+["Import WAV…"],self.sound,3,self.sound_changed)
        for c in range(4): opts.grid_columnconfigure(c,weight=1)

        self.build_pattern_editor(left)
        self.build_setlist(right)

    def combo(self,p,title,values,var,col,cmd=None):
        f=tk.Frame(p,bg="#202326");f.grid(row=0,column=col,padx=7,pady=12,sticky="nsew")
        tk.Label(f,text=title,fg="#9da3a8",bg="#202326",font=("Segoe UI",9)).pack()
        cb=ttk.Combobox(f,values=values,textvariable=var,state="readonly",width=14)
        cb.pack(pady=5)
        if cmd: cb.bind("<<ComboboxSelected>>",cmd)
        return cb

    def build_pattern_editor(self,parent):
        box=tk.Frame(parent,bg="#202326",highlightthickness=1,highlightbackground="#303438")
        box.pack(fill="both",expand=True,pady=(2,10))
        head=tk.Frame(box,bg="#202326");head.pack(fill="x",padx=12,pady=9)
        tk.Label(head,text="RHYTHM PATTERN EDITOR",fg="white",bg="#202326",
                 font=("Segoe UI",12,"bold")).pack(side="left")
        tk.Label(head,text="เลือกเสียงประจำแต่ละจังหวะ",fg="#7e858b",bg="#202326",
                 font=("Segoe UI",9)).pack(side="left",padx=10)
        tk.Button(head,text="CLEAR",command=self.clear_pattern,bg="#24272a",fg="white",
                  bd=0,width=8).pack(side="right")
        tk.Button(head,text="AUTO",command=self.auto_pattern,bg="#70e18c",fg="#101512",
                  bd=0,width=8).pack(side="right",padx=4)

        self.pattern_frame=tk.Frame(box,bg="#202326");self.pattern_frame.pack(fill="both",expand=True,padx=12,pady=8)
        self.render_pattern()

        legend=tk.Label(box,text="ACCENT • CLICK • SOFT • WOOD • CHING • SILENT     |     คลิกปุ่มเพื่อเปลี่ยนเสียง",
                        fg="#6f767c",bg="#202326",font=("Segoe UI",9))
        legend.pack(pady=8)

    def render_pattern(self):
        for w in self.pattern_frame.winfo_children():w.destroy()
        n=int(self.signature.get().split("/")[0])
        if len(self.pattern)!=n:
            self.pattern=(DEFAULT_PATTERN.get(self.signature.get(),["Accent"]+["Soft"]*(n-1)))[:n]
            self.pattern += ["Soft"]*max(0,n-len(self.pattern))
        self.pattern_buttons=[]
        for i,val in enumerate(self.pattern):
            f=tk.Frame(self.pattern_frame,bg="#202326")
            f.pack(side="left",expand=True,fill="both",padx=4)
            tk.Label(f,text=str(i+1),fg="#8e959b",bg="#202326",font=("Segoe UI",9)).pack()
            b=tk.Button(f,text=val.upper(),command=lambda i=i:self.cycle_pattern(i),
                        bg="#70e18c" if val=="Accent" else "#2b2f32",
                        fg="#101512" if val=="Accent" else "white",
                        bd=0,font=("Segoe UI",10,"bold"),height=3)
            b.pack(fill="both",expand=True,pady=5)
            self.pattern_buttons.append(b)

    def cycle_pattern(self,i):
        seq=["Accent","Click","Soft","Wood","Ching"] + [k for k in SOUNDS.keys()
              if k not in {"Accent","Click","Soft","Wood","Ching","Silent"}] + ["Silent"]
        self.pattern[i]=seq[(seq.index(self.pattern[i])+1)%len(seq)]
        self.render_pattern()

    def clear_pattern(self):
        self.pattern=["Silent"]*int(self.signature.get().split("/")[0])
        self.render_pattern()

    def auto_pattern(self):
        n=int(self.signature.get().split("/")[0])
        self.pattern=DEFAULT_PATTERN.get(self.signature.get(),["Accent"]+["Soft"]*(n-1)).copy()
        self.render_pattern()

    def meter_changed(self,e=None):
        self.pattern=[]
        self.render_pattern()
        self.update_beats()

    def update_beats(self):
        n=int(self.signature.get().split("/")[0])
        self.beat_label.config(text="  ".join("●" if i==0 else "○" for i in range(n)))
        self.status.config(text=f"BEAT 1 OF {n}")

    def sound_changed(self,e=None):
        if self.sound.get()=="Import WAV…":
            self.import_sample()
            self.sound.set("Click")
        self.refresh_sound_choices()

    def refresh_sound_choices(self):
        # Find all comboboxes and refresh the one bound to self.sound.
        for w in self.body.winfo_children():
            pass

    def build_setlist(self,parent):
        tk.Label(parent,text="SETLIST",fg="white",bg="#1f2225",
                 font=("Segoe UI",13,"bold")).pack(pady=(16,6))
        self.listbox=tk.Listbox(parent,height=19,width=43,bg="#17191b",fg="white",
                                selectbackground="#70e18c",selectforeground="#101512",
                                bd=0,highlightthickness=0,font=("Segoe UI",10))
        self.listbox.pack(fill="both",expand=True,padx=14)
        for n in self.playlist:self.listbox.insert("end",self.display(n))
        self.listbox.bind("<<ListboxSelect>>", self.select_song)
        row=tk.Frame(parent,bg="#1f2225");row.pack(pady=9)
        for t,c in [("ADD",self.add_song),("REMOVE",self.remove_song),
                    ("◀ PREV",self.prev_song),("NEXT ▶",self.next_song)]:
            tk.Button(row,text=t,command=c,bg="#24272a",fg="white",bd=0,width=9,pady=8).pack(side="left",padx=2)
        tk.Button(parent,text="SAVE PROJECT",command=self.save_project,bg="#70e18c",
                  fg="#101512",bd=0,width=20,pady=8).pack(pady=4)
        tk.Button(parent,text="LOAD PROJECT",command=self.load_project,bg="#24272a",
                  fg="white",bd=0,width=20,pady=8).pack(pady=4)
        tk.Button(parent,text="＋ IMPORT METRONOME SAMPLE",command=self.import_sample,
                  bg="#24272a",fg="white",bd=0,width=26,pady=8).pack(pady=8)
        tk.Label(parent,text="WAV sample ใช้เป็น Click / Accent / Ching ฯลฯ",
                 fg="#666d73",bg="#1f2225",font=("Segoe UI",8)).pack()

    def display(self,n):
        p=self.presets.get(n,{})
        return f"{n}    |    {p.get('bpm',120)} BPM    |    {p.get('signature','4/4')}    |    {p.get('sound','Click')}"

    def bump(self,d):
        self.bpm.set(max(40,min(240,self.bpm.get()+d)));self.bpm_label.config(text=str(self.bpm.get()))

    def tap(self):
        now=time.perf_counter();self.tap_times=[x for x in self.tap_times if now-x<2.5];self.tap_times.append(now)
        if len(self.tap_times)>1:
            gaps=[self.tap_times[i]-self.tap_times[i-1] for i in range(1,len(self.tap_times))]
            self.bpm.set(max(40,min(240,round(60/(sum(gaps)/len(gaps))))));self.bpm_label.config(text=str(self.bpm.get()))
        if len(self.tap_times)>6:self.tap_times=self.tap_times[-4:]

    def play_sample(self,kind):
        if kind=="Silent":return
        name=SOUNDS.get(kind,SOUNDS["Click"])
        path=name if os.path.isabs(name) else os.path.join(SOUND_DIR,name)
        if os.path.exists(path):
            try:winsound.PlaySound(path,winsound.SND_FILENAME|winsound.SND_ASYNC)
            except:pass

    def toggle(self):
        self.stop() if self.running else self.start()

    def start(self):
        if self.running:return
        self.running=True;self.stop_event.clear();self.start_btn.config(text="❚❚ PAUSE",bg="#f0c36a")
        threading.Thread(target=self.loop,daemon=True).start()

    def stop(self):
        self.running=False;self.stop_event.set()
        if hasattr(self,"start_btn"):self.start_btn.config(text="▶ START",bg="#70e18c")

    def loop(self):
        beat=0;next_time=time.perf_counter()
        while not self.stop_event.is_set():
            if not self.pattern:self.auto_pattern()
            kind=self.pattern[beat%len(self.pattern)]
            self.play_sample(kind)
            self.root.after(0,lambda b=beat:self.show_beat(b))
            beat=(beat+1)%int(self.signature.get().split("/")[0])
            if beat==0 and self.trainer:
                self.trainer_count+=1
                if self.trainer_count>=self.trainer_bars:
                    self.trainer_count=0
                    self.bpm.set(min(240,self.bpm.get()+self.trainer_step))
                    self.root.after(0,lambda:self.bpm_label.config(text=str(self.bpm.get())))
            interval=60/max(40,self.bpm.get())
            next_time+=interval
            if self.stop_event.wait(max(0,next_time-time.perf_counter())):break

    def show_beat(self,b):
        n=int(self.signature.get().split("/")[0])
        self.beat_label.config(text="  ".join("●" if i==b else "○" for i in range(n)))
        self.status.config(text=f"BEAT {b+1} OF {n}")

    def select_song(self, event=None):
        sel = self.listbox.curselection()
        if sel:
            was = self.running
            if was: self.stop()
            self.load_song_index(sel[0])
            if was: self.root.after(100, self.start)

    def import_sample(self):
        path = filedialog.askopenfilename(
            title="Import Metronome Sample",
            filetypes=[("WAV audio", "*.wav"), ("Audio", "*.wav *.aiff *.au")]
        )
        if not path:
            return
        name_win = tk.Toplevel(self.root)
        name_win.title("Sample Name")
        name_win.configure(bg="#202326")
        name_win.resizable(False, False)
        tk.Label(name_win, text="ตั้งชื่อ Sample", fg="white", bg="#202326",
                 font=("Segoe UI", 11, "bold")).pack(padx=20, pady=(16,6))
        var = tk.StringVar(value=os.path.splitext(os.path.basename(path))[0])
        ent = tk.Entry(name_win, textvariable=var, width=28)
        ent.pack(padx=20, pady=6)
        def save_sample():
            name = var.get().strip()
            if not name:
                return
            SOUNDS[name] = path
            self.custom_samples[name] = path
            self.save(CUSTOM_SAMPLES_FILE, self.custom_samples)
            # Rebuild pattern editor so the new sample is immediately available.
            self.render_pattern()
            self.sound.set(name)
            name_win.destroy()
            messagebox.showinfo("DOMINO", f"เพิ่ม Sample: {name}")
        tk.Button(name_win, text="ADD SAMPLE", command=save_sample,
                  bg="#70e18c", fg="#101512", bd=0, padx=16, pady=8).pack(pady=(8,16))
        ent.focus_set()

    def add_song(self):
        name=self.song.get().strip()
        if not name:return
        self.presets[name]=self.current_data()
        self.save(PRESET_FILE,self.presets)
        if name not in self.playlist:self.playlist.append(name)
        self.save(SETLIST_FILE,{"playlist":self.playlist})
        self.refresh_setlist()

    def current_data(self):
        return {"bpm":self.bpm.get(),"signature":self.signature.get(),"sound":self.sound.get(),
                "volume":self.volume.get(),"pattern":self.pattern,"subdivision":self.subdivision.get()}

    def save_song(self):
        self.add_song()
        messagebox.showinfo("DOMINO","บันทึกเพลงเรียบร้อย")

    def refresh_setlist(self):
        self.listbox.delete(0,"end")
        for n in self.playlist:self.listbox.insert("end",self.display(n))

    def remove_song(self):
        s=self.listbox.curselection()
        if s:
            self.playlist.pop(s[0]);self.save(SETLIST_FILE,{"playlist":self.playlist});self.refresh_setlist()

    def load_setlist(self):
        d=self.load(SETLIST_FILE,{"playlist":[]});self.playlist=[n for n in d.get("playlist",[]) if n in self.presets]
        if hasattr(self,"listbox"):self.refresh_setlist()

    def load_song_index(self,i):
        if not self.playlist:return
        self.play_index=i%len(self.playlist);name=self.playlist[self.play_index];p=self.presets.get(name,{})
        self.song.set(name);self.bpm.set(p.get("bpm",120));self.bpm_label.config(text=str(self.bpm.get()))
        self.signature.set(p.get("signature","4/4"));self.sound.set(p.get("sound","Click"))
        self.volume.set(p.get("volume",80));self.subdivision.set(p.get("subdivision","Quarter"))
        self.pattern=p.get("pattern",DEFAULT_PATTERN.get(self.signature.get(),[])).copy()
        self.render_pattern();self.update_beats()
        self.listbox.selection_clear(0,"end");self.listbox.selection_set(self.play_index)

    def next_song(self):
        if self.playlist:
            was=self.running;self.stop();self.load_song_index(self.play_index+1)
            if was:self.root.after(100,self.start)

    def prev_song(self):
        if self.playlist:
            was=self.running;self.stop();self.load_song_index(self.play_index-1)
            if was:self.root.after(100,self.start)

    def save_project(self):
        path=filedialog.asksaveasfilename(defaultextension=".domino",filetypes=[("Domino Project","*.domino")])
        if path:
            self.save(path,{"version":5,"playlist":self.playlist,"presets":self.presets,
                       "custom_samples":self.custom_samples,"current":self.play_index})
            messagebox.showinfo("DOMINO","Project saved")

    def load_project(self):
        path=filedialog.askopenfilename(filetypes=[("Domino Project","*.domino")])
        if not path:return
        d=self.load(path,{})
        self.playlist=d.get("playlist",[]);self.presets=d.get("presets",{})
        self.custom_samples=d.get("custom_samples",self.custom_samples)
        for k,v in self.custom_samples.items(): SOUNDS[k]=v
        self.play_index=d.get("current",0)
        self.save(PRESET_FILE,self.presets);self.save(SETLIST_FILE,{"playlist":self.playlist})
        self.build_editor()
        if self.playlist:self.load_song_index(self.play_index)

    def performance_mode(self):
        self.performance=not self.performance
        if not self.performance:
            self.build_editor();return
        self.clear_body()
        f=tk.Frame(self.body,bg="#070809");f.pack(fill="both",expand=True)
        tk.Label(f,text="DOMINO PERFORMANCE",fg="#6f767c",bg="#070809",
                 font=("Segoe UI",12)).pack(pady=18)
        self.perf_song=tk.Label(f,text=self.song.get(),fg="white",bg="#070809",
                                font=("Segoe UI",28,"bold"));self.perf_song.pack(pady=6)
        self.perf_bpm=tk.Label(f,text=str(self.bpm.get()),fg="#70e18c",bg="#070809",
                               font=("Segoe UI",150,"bold"));self.perf_bpm.pack()
        tk.Label(f,text="BPM",fg="#7f878d",bg="#070809",font=("Segoe UI",16)).pack()
        self.perf_pattern=tk.Label(f,text="●  ○  ○  ○",fg="#70e18c",bg="#070809",
                                   font=("Segoe UI",40));self.perf_pattern.pack(pady=18)
        tk.Label(f,text="SPACE START/STOP   •   ← PREV   •   → NEXT   •   P EXIT",
                 fg="#626a70",bg="#070809",font=("Segoe UI",10)).pack(pady=12)
        self.root.bind("p",lambda e:self.performance_mode())

if __name__=="__main__":
    root=tk.Tk()
    DominoV4(root)
    root.mainloop()
