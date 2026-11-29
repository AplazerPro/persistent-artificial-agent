"""Tkinter experiment launcher, progress monitor, and world preview."""
from __future__ import annotations
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from typing import Any
from .configuration import PROFILE_DIR, load_configuration
from .runtime import create_world_runtime
from .reporting import write_reports, aggregate_results
from .runner import ExperimentRunner
from .world_visualization import build_world_preview, TERRAIN_COLORS, WATER_COLOR

ROOT=Path(__file__).resolve().parents[2]

class ExperimentApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Persistent Agent — Experiment 001")
        self.geometry("1200x850")
        self.minsize(900,650)
        self.queue:queue.Queue=queue.Queue()
        self.worker:threading.Thread|None=None
        self.stop_event=threading.Event()
        self.results=[]
        self._build()
        self._refresh_preview()
        self.after(150,self._poll)
    def _profiles(self):
        profiles=["baseline_001"]
        if PROFILE_DIR.exists():
            profiles.extend(sorted(p.stem for p in PROFILE_DIR.glob("*.json") if p.stem!="baseline_001"))
        return list(dict.fromkeys(profiles))
    def _build(self):
        top=ttk.Frame(self,padding=10); top.pack(fill="x")
        ttk.Label(top,text="Experiment 001",font=("Segoe UI",18,"bold")).pack(anchor="w")
        ttk.Label(top,text="Run episodes, inspect generated worlds, and export experiment reports.").pack(anchor="w")
        controls=ttk.LabelFrame(self,text="Run controls",padding=8); controls.pack(fill="x",padx=10,pady=4)
        self.profile=tk.StringVar(value="baseline_001")
        self.condition=tk.StringVar(value="learning")
        self.seed=tk.StringVar(value="1"); self.episodes=tk.StringVar(value="10")
        self.max_actions=tk.StringVar(value="10000"); self.epsilon=tk.StringVar(value="0.10")
        self.run_id=tk.StringVar(value="experiment_001_run")
        self.output=tk.StringVar(value=str(ROOT/"reports"/"experiments"))
        self.checkpoint=tk.StringVar(value=str(ROOT/"reports"/"checkpoints"/"agent_checkpoint.json"))
        self.load_checkpoint=tk.StringVar(value="")
        self.trace=tk.BooleanVar(value=False)
        rows=[
            ("Profile",self.profile,ttk.Combobox,{"values":self._profiles(),"state":"readonly"}),
            ("Starting seed",self.seed,ttk.Entry,{}),("Episodes",self.episodes,ttk.Entry,{}),
            ("Max actions / episode (0=full)",self.max_actions,ttk.Entry,{}),("Exploration ε",self.epsilon,ttk.Entry,{}),
            ("Run ID",self.run_id,ttk.Entry,{})
        ]
        for i,(label,var,widget,kwargs) in enumerate(rows):
            ttk.Label(controls,text=label).grid(row=i//3,column=(i%3)*2,sticky="w",padx=5,pady=3)
            w=widget(controls,textvariable=var,**kwargs)
            w.grid(row=i//3,column=(i%3)*2+1,sticky="ew",padx=5,pady=3)
            if label=="Profile": w.bind("<<ComboboxSelected>>",lambda _e:self._refresh_preview())
        for c in range(6): controls.columnconfigure(c,weight=1)
        ttk.Label(controls,text="Condition").grid(row=2,column=0,sticky="w",padx=5,pady=3)
        ttk.Combobox(controls,textvariable=self.condition,values=("learning","control"),state="readonly").grid(row=2,column=1,sticky="ew",padx=5,pady=3)
        pathrow=ttk.Frame(controls); pathrow.grid(row=3,column=0,columnspan=6,sticky="ew",pady=3)
        ttk.Label(pathrow,text="Reports folder").pack(side="left")
        ttk.Entry(pathrow,textvariable=self.output).pack(side="left",fill="x",expand=True,padx=5)
        ttk.Button(pathrow,text="Browse",command=self._browse_output).pack(side="left")
        checkpointrow=ttk.Frame(controls); checkpointrow.grid(row=4,column=0,columnspan=6,sticky="ew",pady=3)
        ttk.Label(checkpointrow,text="Auto checkpoint").pack(side="left")
        ttk.Entry(checkpointrow,textvariable=self.checkpoint).pack(side="left",fill="x",expand=True,padx=5)
        ttk.Button(checkpointrow,text="Browse",command=self._browse_checkpoint).pack(side="left")
        loadrow=ttk.Frame(controls); loadrow.grid(row=5,column=0,columnspan=6,sticky="ew",pady=3)
        ttk.Label(loadrow,text="Load checkpoint (optional)").pack(side="left")
        ttk.Entry(loadrow,textvariable=self.load_checkpoint).pack(side="left",fill="x",expand=True,padx=5)
        ttk.Button(loadrow,text="Select",command=self._choose_checkpoint).pack(side="left")
        ttk.Checkbutton(controls,text="Keep detailed action traces (memory-heavy)",variable=self.trace).grid(row=6,column=0,columnspan=3,sticky="w",padx=5)
        buttons=ttk.Frame(controls); buttons.grid(row=6,column=3,columnspan=3,sticky="e")
        self.start_btn=ttk.Button(buttons,text="Start experiment",command=self._start); self.start_btn.pack(side="left",padx=4)
        self.stop_btn=ttk.Button(buttons,text="Stop after current episode",command=self._stop,state="disabled"); self.stop_btn.pack(side="left",padx=4)
        self.settings_btn=ttk.Button(buttons,text="Settings editor",command=self._open_settings); self.settings_btn.pack(side="left",padx=4)
        progress=ttk.Frame(self,padding=(10,2)); progress.pack(fill="x")
        self.progress=ttk.Progressbar(progress,mode="determinate"); self.progress.pack(fill="x")
        self.status=tk.StringVar(value="Ready.")
        ttk.Label(progress,textvariable=self.status).pack(anchor="w")
        notebook=ttk.Notebook(self); notebook.pack(fill="both",expand=True,padx=10,pady=8)
        preview=ttk.Frame(notebook); results=ttk.Frame(notebook); logs=ttk.Frame(notebook)
        notebook.add(preview,text="World preview"); notebook.add(results,text="Episode results"); notebook.add(logs,text="Run log")
        preview_top=ttk.Frame(preview); preview_top.pack(fill="x",padx=5,pady=5)
        ttk.Button(preview_top,text="Refresh preview",command=self._refresh_preview).pack(side="left")
        self.preview_info=ttk.Label(preview_top,text=""); self.preview_info.pack(side="left",padx=8)
        self.canvas=tk.Canvas(preview,background="#f0f0f0",width=650,height=600,highlightthickness=0)
        self.canvas.pack(side="left",fill="both",expand=True,padx=5,pady=5)
        legend=ttk.Frame(preview,padding=10); legend.pack(side="left",fill="y")
        ttk.Label(legend,text="Legend",font=("Segoe UI",11,"bold")).pack(anchor="w")
        for name,color in TERRAIN_COLORS.items():
            self._legend(legend,name,color)
        self._legend(legend,"water",WATER_COLOR)
        ttk.Label(legend,text="Resource markers: b berries | m mushrooms | f fruit | W wood | S stone | p seeds | * multiple",wraplength=220).pack(anchor="w",pady=5)
        ttk.Label(legend,text="Spawn: red circle",wraplength=220).pack(anchor="w")
        self.table=ttk.Treeview(results,columns=("episode","seed","status","days","reward","energy","hunger","actions"),show="headings",height=16)
        for col,label,width in [("episode","Episode",70),("seed","Seed",80),("status","Outcome",200),("days","Days",80),("reward","Reward",90),("energy","Energy",90),("hunger","Hunger",90),("actions","Actions",90)]:
            self.table.heading(col,text=label); self.table.column(col,width=width,anchor="center")
        self.table.pack(fill="both",expand=True,padx=5,pady=5)
        self.log=tk.Text(logs,wrap="word",height=20); self.log.pack(fill="both",expand=True,padx=5,pady=5)
    def _legend(self,parent,label,color):
        row=ttk.Frame(parent); row.pack(anchor="w",pady=2)
        swatch=tk.Canvas(row,width=18,height=18,highlightthickness=0); swatch.pack(side="left")
        swatch.create_rectangle(1,1,17,17,fill=color,outline="#444")
        ttk.Label(row,text=label).pack(side="left",padx=4)
    def _browse_output(self):
        chosen=filedialog.askdirectory(initialdir=self.output.get() or str(ROOT))
        if chosen:self.output.set(chosen)
    def _browse_checkpoint(self):
        chosen=filedialog.asksaveasfilename(initialdir=str(ROOT/"reports"/"checkpoints"),defaultextension=".json",filetypes=[("JSON","*.json")])
        if chosen:self.checkpoint.set(chosen)
    def _choose_checkpoint(self):
        chosen=filedialog.askopenfilename(filetypes=[("JSON checkpoint","*.json"),("All files","*.*")])
        if chosen:self.load_checkpoint.set(chosen)
    def _open_settings(self):
        subprocess.Popen([sys.executable,str(ROOT/"run_settings.py")],cwd=str(ROOT))
    def _refresh_preview(self):
        try:
            seed=int(self.seed.get()); runtime=create_world_runtime(self.profile.get(),seed)
            data=build_world_preview(runtime)
            self.canvas.delete("all")
            cell=min(28,max(8,560//max(data["width"],data["height"])))
            for tile in data["tiles"]:
                x0=tile["x"]*cell;y0=tile["y"]*cell
                self.canvas.create_rectangle(x0,y0,x0+cell,y0+cell,fill=tile["color"],outline="#505050",width=0.5)
                if tile["marker"]:
                    self.canvas.create_text(x0+cell/2,y0+cell/2,text=tile["marker"],font=("Segoe UI",max(7,int(cell*.6)),"bold"),fill="#222")
                if tile["spawn"]:
                    self.canvas.create_oval(x0+cell*.15,y0+cell*.15,x0+cell*.85,y0+cell*.85,fill="#d83d3d",outline="#fff",width=1)
            self.canvas.configure(scrollregion=(0,0,data["width"]*cell,data["height"]*cell))
            self.preview_info.configure(text=f"Seed {seed} | {data['width']}×{data['height']} | Spawn ({data['spawn']['x']},{data['spawn']['y']})")
        except Exception as exc:
            messagebox.showerror("Preview error",str(exc))
    def _start(self):
        if self.worker and self.worker.is_alive():return
        try:
            seed=int(self.seed.get()); count=int(self.episodes.get()); max_actions=int(self.max_actions.get())
            epsilon=float(self.epsilon.get())
            if count<1 or max_actions<0 or not 0<=epsilon<=1: raise ValueError("Episodes must be positive; max actions nonnegative; epsilon in [0,1].")
            profile=self.profile.get(); condition=self.condition.get(); loadpath=self.load_checkpoint.get().strip()
            if condition=="control" and loadpath:
                raise ValueError("The control condition cannot load a learning checkpoint. Clear the Load checkpoint field.")
            checkpoint=self.checkpoint.get().strip()
            output=self.output.get().strip(); runid=self.run_id.get().strip() or "run"
        except Exception as exc:
            messagebox.showerror("Invalid run settings",str(exc));return
        self.results=[];self.table.delete(*self.table.get_children());self.log.delete("1.0","end")
        self.progress.configure(maximum=count,value=0)
        self.stop_event.clear(); self.start_btn.configure(state="disabled"); self.stop_btn.configure(state="normal")
        self.status.set("Starting…")
        self.worker=threading.Thread(target=self._worker,args=(profile,seed,count,max_actions,epsilon,checkpoint,loadpath,output,runid,self.trace.get(),condition),daemon=True)
        self.worker.start()
    def _worker(self,profile,seed,count,max_actions,epsilon,checkpoint,loadpath,output,runid,keep_trace,condition):
        try:
            cp=Path(checkpoint) if checkpoint else None
            runner=ExperimentRunner(profile,exploration_rate=epsilon,checkpoint_path=cp,learning_enabled=(condition=="learning"))
            if loadpath:runner.load_checkpoint(loadpath)
            results=[]
            for i in range(count):
                if self.stop_event.is_set():break
                result=runner.run_episode(seed+i,max_actions=None if max_actions==0 else max_actions,keep_trace=keep_trace)
                results.append(result)
                self.queue.put(("episode",i+1,result))
            paths=write_reports(results,output,run_id=runid,learning_summary=runner.learning_summary())
            summary=aggregate_results(results,learning_summary=runner.learning_summary())["summary"]
            self.queue.put(("finished",paths,summary,len(results),self.stop_event.is_set()))
        except Exception as exc:
            self.queue.put(("error",str(exc)))
    def _stop(self):
        self.stop_event.set();self.status.set("Stopping after current episode…");self.stop_btn.configure(state="disabled")
    def _poll(self):
        try:
            while True:
                message=self.queue.get_nowait()
                if message[0]=="episode":
                    _,index,result=message
                    outcome=result.terminal_reason
                    reward="—" if result.terminal_reward is None else f"{result.terminal_reward:.2f}"
                    self.table.insert("", "end",values=(index,result.seed,outcome,result.days,reward,f"{result.final_energy:.1f}",f"{result.final_hunger:.1f}",result.action_count))
                    self.progress.configure(value=index)
                    self.status.set(f"Episode {index}: {outcome} | {result.days} days | reward {reward}")
                    self.log.insert("end",f"Episode {index}, seed {result.seed}: {outcome}, ticks={result.ticks}, reward={reward}\n")
                    self.log.see("end")
                elif message[0]=="finished":
                    _,paths,summary,n,stopped=message
                    self.status.set(f"Finished {n} episodes"+(" (stopped early)" if stopped else "")+f". Completion rate: {summary['completion_rate']}")
                    self.log.insert("end","\nReports written:\n"+ "\n".join(paths.values())+"\n")
                    self.start_btn.configure(state="normal");self.stop_btn.configure(state="disabled")
                    messagebox.showinfo("Experiment complete","Reports saved:\n"+ "\n".join(paths.values()))
                elif message[0]=="error":
                    self.status.set("Error.")
                    self.start_btn.configure(state="normal");self.stop_btn.configure(state="disabled")
                    messagebox.showerror("Experiment error",message[1])
        except queue.Empty:pass
        self.after(150,self._poll)

def main():
    ExperimentApp().mainloop()

if __name__=="__main__":main()
