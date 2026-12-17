import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText
import random
import os
import json
from datetime import datetime

class QuestionSelectorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Question Selector")
        self.root.geometry("480x360")
        self.root.minsize(420, 320)
        # Keep the app window always on top
        try:
            self.root.attributes('-topmost', True)
        except Exception:
            pass

        # Apply a simple ttk style for a cleaner look
        style = ttk.Style()
        try:
            style.theme_use('clam')
        except Exception:
            pass
        style.configure('TLabel', font=('Segoe UI', 10))
        style.configure('Header.TLabel', font=('Segoe UI', 12, 'bold'))
        style.configure('TButton', font=('Segoe UI', 10))

        # Notebook with Selector and History tabs
        notebook = ttk.Notebook(root)
        notebook.grid(row=0, column=0, sticky='nsew')

        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        selector_tab = ttk.Frame(notebook, padding=12)
        history_tab = ttk.Frame(notebook, padding=12)
        notebook.add(selector_tab, text='Selector')
        notebook.add(history_tab, text='History')

        selector_tab.columnconfigure(1, weight=1)

        # Header
        ttk.Label(selector_tab, text="Question Selector", style='Header.TLabel').grid(row=0, column=0, columnspan=2, sticky='w', pady=(0, 8))

        # Mode selector (Proportion or Fixed count) and input
        mode_frame = ttk.Frame(selector_tab)
        mode_frame.grid(row=1, column=0, padx=(0,8), pady=6, sticky='w')
        ttk.Label(mode_frame, text='Mode').grid(row=0, column=0, sticky='w')
        self.mode_var = tk.StringVar(value='proportion')
        ttk.Radiobutton(mode_frame, text='Proportion', variable=self.mode_var, value='proportion', command=self.update_mode).grid(row=1, column=0, sticky='w')
        ttk.Radiobutton(mode_frame, text='Fixed count', variable=self.mode_var, value='count', command=self.update_mode).grid(row=2, column=0, sticky='w')

        # Input area (scale OR count entry) share the same grid cell
        self.proportion_var = tk.IntVar(value=35)
        scale_frame = ttk.Frame(selector_tab)
        scale_frame.grid(row=1, column=1, sticky='ew')
        scale_frame.columnconfigure(0, weight=1)
        self.proportion_scale = ttk.Scale(scale_frame, from_=0, to=100, orient='horizontal', variable=self.proportion_var,
                          command=lambda v: self.proportion_label.config(text=f"{int(float(v))}%"))
        self.proportion_scale.grid(row=0, column=0, sticky='ew')
        self.proportion_label = ttk.Label(scale_frame, text=f"{self.proportion_var.get()}%", width=6)
        self.proportion_label.grid(row=0, column=1, padx=(8,0))

        # Fixed count input (hidden by default)
        self.count_var = tk.IntVar(value=1)
        self.count_entry = ttk.Entry(scale_frame, textvariable=self.count_var, width=8)
        # keep both widgets in place but hide count_entry initially
        self.count_entry.grid(row=0, column=0, sticky='w')
        self.count_entry.grid_remove()

        # First Question
        ttk.Label(selector_tab, text="First Question").grid(row=2, column=0, padx=(0,8), pady=6, sticky="w")
        self.first_var = tk.StringVar()
        ttk.Entry(selector_tab, textvariable=self.first_var).grid(row=2, column=1, padx=(0,0), pady=6, sticky='ew')

        # Last Question
        ttk.Label(selector_tab, text="Last Question").grid(row=3, column=0, padx=(0,8), pady=6, sticky="w")
        self.last_var = tk.StringVar()
        ttk.Entry(selector_tab, textvariable=self.last_var).grid(row=3, column=1, padx=(0,0), pady=6, sticky='ew')

        # Button
        ttk.Button(selector_tab, text="Generate Questions", command=self.generate_questions).grid(row=4, column=0, columnspan=2, pady=(12, 8))

        # Path to state file for persistence
        self.state_path = os.path.join(os.path.dirname(__file__), 'question_selector_state.json')

        # Separator and Output area
        ttk.Separator(selector_tab, orient='horizontal').grid(row=5, column=0, columnspan=2, sticky='ew', pady=(8,10))
        ttk.Label(selector_tab, text="Selected Questions").grid(row=6, column=0, columnspan=2, padx=0, pady=(0, 6), sticky='w')
        self.output_text = ScrolledText(selector_tab, height=8)
        self.output_text.grid(row=7, column=0, columnspan=2, sticky='nsew')
        # Text tags: primary for selected questions, secondary for summary metadata
        self.output_text.tag_configure('primary', font=('Segoe UI', 11, 'bold'))
        self.output_text.tag_configure('secondary', font=('Segoe UI', 9), foreground='#666666')
        selector_tab.rowconfigure(7, weight=1)

        # --- History tab UI ---
        history_tab.columnconfigure(1, weight=1)
        ttk.Label(history_tab, text='History', style='Header.TLabel').grid(row=0, column=0, columnspan=2, sticky='w', pady=(0,8))

        list_frame = ttk.Frame(history_tab)
        list_frame.grid(row=1, column=0, sticky='nsw')
        list_frame.rowconfigure(0, weight=1)
        self.history_listbox = tk.Listbox(list_frame, height=12)
        self.history_listbox.grid(row=0, column=0, sticky='ns')
        list_scroll = ttk.Scrollbar(list_frame, orient='vertical', command=self.history_listbox.yview)
        list_scroll.grid(row=0, column=1, sticky='ns')
        self.history_listbox.config(yscrollcommand=list_scroll.set)
        self.history_listbox.bind('<<ListboxSelect>>', lambda e: self.show_history_detail())

        detail_frame = ttk.Frame(history_tab)
        detail_frame.grid(row=1, column=1, sticky='nsew')
        detail_frame.rowconfigure(0, weight=1)
        self.history_text = ScrolledText(detail_frame, height=12)
        self.history_text.grid(row=0, column=0, sticky='nsew')
        self.history_text.tag_configure('primary', font=('Segoe UI', 11, 'bold'))
        self.history_text.tag_configure('secondary', font=('Segoe UI', 9), foreground='#666666')
        # History controls
        ctrl_frame = ttk.Frame(history_tab)
        ctrl_frame.grid(row=2, column=0, columnspan=2, sticky='ew', pady=(8,0))
        ttk.Button(ctrl_frame, text='Delete Selected', command=self.delete_history_item).grid(row=0, column=0, padx=(0,8))
        ttk.Button(ctrl_frame, text='Clear History', command=self.clear_history).grid(row=0, column=1)

        # history data (will be loaded from state file)
        self.history = []

        # load persisted state (history restored after UI created)
        self.load_state()
        self.update_mode()
    
    def generate_questions(self):
        try:
            proportion = float(self.proportion_var.get())
            first = int(self.first_var.get())
            last = int(self.last_var.get())
            
            if proportion < 0 or proportion > 100:
                messagebox.showerror("Error", "Proportion must be between 0 and 100")
                return
            
            if first > last:
                messagebox.showerror("Error", "First Question must be less than or equal to Last Question")
                return
            
            total_questions = last - first + 1
            if self.mode_var.get() == 'count':
                try:
                    num_selected = int(self.count_var.get())
                except Exception:
                    messagebox.showerror("Error", "Please enter a valid count")
                    return
            else:
                num_selected = int((proportion / 100) * total_questions)
            
            question_range = list(range(first, last + 1))
            selected_questions = random.sample(question_range, min(num_selected, len(question_range)))
            selected_questions.sort()
            
            self.output_text.delete(1.0, tk.END)
            # Primary content: the actual selected question numbers
            numbers = ", ".join(map(str, selected_questions)) if selected_questions else "(none)"
            self.output_text.insert(tk.END, numbers + "\n\n", 'primary')

            # Secondary content: compact summary metadata
            self.output_text.insert(tk.END, "Details:\n", 'secondary')
            self.output_text.insert(tk.END, f"  Total Questions: {total_questions}\n", 'secondary')
            self.output_text.insert(tk.END, f"  Proportion: {proportion}%\n", 'secondary')
            self.output_text.insert(tk.END, f"  Selected: {num_selected} questions\n", 'secondary')

            # Save current inputs for next run
            # record history entry
            entry = {
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'first': first,
                'last': last,
                'proportion': int(proportion),
                'selected': selected_questions
            }
            self.history.insert(0, entry)
            self.refresh_history_list()
            self.save_state()
        
        except ValueError:
            messagebox.showerror("Error", "Please enter valid numbers")

    def save_state(self):
        data = {
            'proportion': int(self.proportion_var.get()),
            'first': self.first_var.get(),
            'last': self.last_var.get(),
            'history': self.history
            ,
            'mode': self.mode_var.get(),
            'count': int(self.count_var.get())
        }
        try:
            with open(self.state_path, 'w') as f:
                json.dump(data, f)
        except Exception:
            pass

    def load_state(self):
        try:
            if os.path.exists(self.state_path):
                with open(self.state_path, 'r') as f:
                    data = json.load(f)
                if 'proportion' in data:
                    try:
                        self.proportion_var.set(int(data.get('proportion', 35)))
                        self.proportion_label.config(text=f"{int(self.proportion_var.get())}%")
                    except Exception:
                        pass
                if 'first' in data:
                    self.first_var.set(str(data.get('first', '')))
                if 'last' in data:
                    self.last_var.set(str(data.get('last', '')))
                if 'history' in data and isinstance(data.get('history'), list):
                    # restore saved history (saved as newest-first)
                    self.history = data.get('history', [])
                    self.refresh_history_list()
                if 'mode' in data:
                    try:
                        self.mode_var.set(str(data.get('mode', 'proportion')))
                    except Exception:
                        pass
                if 'count' in data:
                    try:
                        self.count_var.set(int(data.get('count', 1)))
                    except Exception:
                        pass
        except Exception:
            pass

    def refresh_history_list(self):
        # refresh the listbox display from self.history
        self.history_listbox.delete(0, tk.END)
        for i, h in enumerate(self.history):
            ts = h.get('timestamp', '')
            count = len(h.get('selected', []))
            label = f"{ts} — {count} selected ({h.get('first')}-{h.get('last')}) {h.get('proportion')}%"
            self.history_listbox.insert(tk.END, label)

    def update_mode(self):
        mode = self.mode_var.get()
        if mode == 'count':
            # hide scale, show count entry
            try:
                self.proportion_scale.grid_remove()
                self.proportion_label.grid_remove()
                self.count_entry.grid()
            except Exception:
                pass
        else:
            # show scale, hide count entry
            try:
                self.count_entry.grid_remove()
                self.proportion_scale.grid()
                self.proportion_label.grid()
            except Exception:
                pass

    def show_history_detail(self):
        sel = self.history_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        try:
            h = self.history[idx]
        except Exception:
            return
        self.history_text.delete(1.0, tk.END)
        nums = ", ".join(map(str, h.get('selected', []))) if h.get('selected') else "(none)"
        self.history_text.insert(tk.END, nums + "\n\n", 'primary')
        self.history_text.insert(tk.END, "Details:\n", 'secondary')
        self.history_text.insert(tk.END, f"  Timestamp: {h.get('timestamp')}\n", 'secondary')
        self.history_text.insert(tk.END, f"  Range: {h.get('first')}-{h.get('last')}\n", 'secondary')
        self.history_text.insert(tk.END, f"  Proportion: {h.get('proportion')}%\n", 'secondary')

    def delete_history_item(self):
        sel = self.history_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        try:
            del self.history[idx]
        except Exception:
            return
        self.refresh_history_list()
        self.history_text.delete(1.0, tk.END)
        self.save_state()

    def clear_history(self):
        if messagebox.askyesno('Clear History', 'Clear all saved history?'):
            self.history = []
            self.refresh_history_list()
            self.history_text.delete(1.0, tk.END)
            self.save_state()

if __name__ == "__main__":
    root = tk.Tk()
    app = QuestionSelectorApp(root)
    root.mainloop()
