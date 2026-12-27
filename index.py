"""Smart Study Planner — run with python smart_study_planner.py."""
import json
from datetime import date, datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

DATA = Path(__file__).with_name('study_tasks.json')
BG, CARD, INK, MUTED = '#101827', '#1c283b', '#edf3ff', '#a7b6cc'
ACCENT, GREEN = '#8b7cff', '#54d6ae'


class Planner(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Study Studio | Smart Study Planner')
        self.geometry('960x700')
        self.minsize(760, 570)
        self.configure(bg=BG)
        self.tasks = []
        if DATA.exists():
            try:
                self.tasks = json.loads(DATA.read_text(encoding='utf-8'))
            except (ValueError, OSError) as exc:
                messagebox.showerror('Could not load tasks', str(exc))
        self.remaining, self.running, self.timer_id = 25 * 60, False, None
        self.style = ttk.Style(self)
        self.style.theme_use('clam')
        self.style.configure('Treeview', background=CARD, fieldbackground=CARD,
                             foreground=INK, rowheight=34, borderwidth=0)
        self.style.configure('Treeview.Heading', background='#29374d', foreground=INK)
        self.style.map('Treeview', background=[('selected', '#51469c')])
        self.style.configure('Study.Horizontal.TProgressbar', background=GREEN,
                             troughcolor='#29374d')
        self.build()
        self.refresh()

    def label(self, parent, text, size=11, color=INK, **kw):
        return tk.Label(parent, text=text, bg=parent.cget('bg'), fg=color,
                        font=('Segoe UI', size), **kw)

    def button(self, parent, text, command, color=ACCENT):
        return tk.Button(parent, text=text, command=command, bg=color, fg='#101827',
                         activebackground=GREEN, relief='flat', padx=12, pady=7,
                         cursor='hand2', font=('Segoe UI', 10, 'bold'))

    def build(self):
        outer = tk.Frame(self, bg=BG, padx=24, pady=18)
        outer.pack(fill='both', expand=True)
        self.label(outer, 'STUDY STUDIO', 10, ACCENT).pack(anchor='w')
        self.label(outer, 'Smart Study Planner', 27).pack(anchor='w')
        self.label(outer, date.today().strftime('%A, %B %d, %Y'), 11, MUTED).pack(anchor='w')
        stats = tk.Frame(outer, bg=BG)
        stats.pack(fill='x', pady=16)
        self.stat_labels = []
        for title in ('All tasks', 'Completed', 'Due today'):
            box = tk.Frame(stats, bg=CARD, padx=16, pady=10)
            box.pack(side='left', fill='x', expand=True, padx=4)
            self.label(box, title, 10, MUTED).pack(anchor='w')
            value = self.label(box, '0', 23, GREEN)
            value.pack(anchor='w')
            self.stat_labels.append(value)
        self.progress = ttk.Progressbar(outer, style='Study.Horizontal.TProgressbar', maximum=100)
        self.progress.pack(fill='x', pady=(0, 12))
        body = tk.Frame(outer, bg=BG)
        body.pack(fill='both', expand=True)
        left = tk.Frame(body, bg=CARD, padx=14, pady=14)
        left.pack(side='left', fill='both', expand=True, padx=(0, 10))
        self.label(left, 'Study tasks', 17).pack(anchor='w')
        form = tk.Frame(left, bg=CARD)
        form.pack(fill='x', pady=8)
        self.name, self.subject = tk.StringVar(), tk.StringVar()
        self.due = tk.StringVar(value=date.today().isoformat())
        self.priority = tk.StringVar(value='Medium')
        for col, (title, var) in enumerate((('Task', self.name), ('Subject', self.subject), ('Due (YYYY-MM-DD)', self.due))):
            self.label(form, title, 9, MUTED).grid(row=0, column=col, sticky='w', padx=2)
            tk.Entry(form, textvariable=var, width=12, bg='#29374d', fg=INK,
                     insertbackground=INK, relief='flat').grid(row=1, column=col, sticky='ew', padx=2, ipady=5)
            form.columnconfigure(col, weight=1)
        controls = tk.Frame(left, bg=CARD)
        controls.pack(fill='x', pady=5)
        ttk.Combobox(controls, textvariable=self.priority, values=('Low', 'Medium', 'High'),
                     state='readonly', width=9).pack(side='left')
        self.button(controls, '+ Add task', self.add).pack(side='left', padx=8)
        self.filter = tk.StringVar(value='All')
        filt = ttk.Combobox(controls, textvariable=self.filter, values=('All', 'Open', 'Completed'),
                            state='readonly', width=10)
        filt.pack(side='right')
        filt.bind('<<ComboboxSelected>>', lambda _: self.refresh())
        self.tree = ttk.Treeview(left, columns=('task', 'subject', 'due', 'priority', 'status'), show='headings', height=8)
        for col, width in zip(self.tree['columns'], (135, 85, 90, 65, 72)):
            self.tree.heading(col, text=col.title())
            self.tree.column(col, width=width, minwidth=45, stretch=True)
        self.tree.pack(fill='both', expand=True, pady=8)
        actions = tk.Frame(left, bg=CARD)
        actions.pack(fill='x')
        self.button(actions, 'Toggle done', self.toggle, GREEN).pack(side='left')
        self.button(actions, 'Delete', self.delete, '#f49aab').pack(side='left', padx=8)
        right = tk.Frame(body, bg=CARD, padx=14, pady=14)
        right.pack(side='right', fill='y')
        self.label(right, 'Focus room', 16).pack(anchor='w')
        self.label(right, 'Pomodoro timer', 10, MUTED).pack(anchor='w')
        self.clock = self.label(right, '25:00', 30, ACCENT)
        self.clock.pack(pady=20)
        self.button(right, 'Start / Pause', self.start).pack(fill='x', pady=4)
        self.button(right, 'Reset', self.reset, GREEN).pack(fill='x', pady=4)
        self.label(right, 'One task at a time.\nTake a break after focus.', 10, MUTED, justify='left').pack(anchor='w', pady=16)

    def save(self):
        try:
            DATA.write_text(json.dumps(self.tasks, indent=2), encoding='utf-8')
        except OSError as exc:
            messagebox.showerror('Could not save', str(exc))

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for i, task in enumerate(self.tasks):
            status = 'Done' if task['done'] else 'Open'
            if self.filter.get() in ('All', 'Completed' if task['done'] else 'Open'):
                self.tree.insert('', 'end', iid=str(i), values=(task['name'], task['subject'], task['due'], task['priority'], status))
        done = sum(t['done'] for t in self.tasks)
        today = sum(not t['done'] and t['due'] == date.today().isoformat() for t in self.tasks)
        for label, value in zip(self.stat_labels, (len(self.tasks), done, today)):
            label.config(text=str(value))
        self.progress['value'] = 100 * done / len(self.tasks) if self.tasks else 0

    def add(self):
        if not self.name.get().strip():
            messagebox.showwarning('Task needed', 'Enter a task name.')
            return
        try:
            due = datetime.strptime(self.due.get(), '%Y-%m-%d').date().isoformat()
        except ValueError:
            messagebox.showwarning('Invalid date', 'Use YYYY-MM-DD.')
            return
        self.tasks.append(dict(name=self.name.get().strip(), subject=self.subject.get().strip() or 'General',
                               due=due, priority=self.priority.get(), done=False))
        self.name.set('')
        self.save()
        self.refresh()

    def toggle(self):
        for item in self.tree.selection():
            t = self.tasks[int(item)]
            t['done'] = not t['done']
        self.save()
        self.refresh()

    def delete(self):
        selected = self.tree.selection()
        if selected and messagebox.askyesno('Delete tasks', 'Delete selected tasks?'):
            for i in sorted(map(int, selected), reverse=True):
                del self.tasks[i]
            self.save()
            self.refresh()

    def show_time(self):
        self.clock.config(text=f'{self.remaining // 60:02d}:{self.remaining % 60:02d}')

    def tick(self):
        self.timer_id = None
        if not self.running:
            return
        self.remaining = max(0, self.remaining - 1)
        self.show_time()
        if self.remaining == 0:
            self.running = False
            messagebox.showinfo('Focus complete', 'Session complete! Time for a break.')
        else:
            self.timer_id = self.after(1000, self.tick)

    def start(self):
        self.running = not self.running
        if self.running:
            if self.remaining == 0:
                self.remaining = 25 * 60
            self.show_time()
            self.timer_id = self.after(1000, self.tick)
        elif self.timer_id:
            self.after_cancel(self.timer_id)
            self.timer_id = None

    def reset(self):
        self.running = False
        if self.timer_id:
            self.after_cancel(self.timer_id)
            self.timer_id = None
        self.remaining = 25 * 60
        self.show_time()


if __name__ == '__main__':
    Planner().mainloop()
