#!/usr/bin/env python3
"""
Code Navigator Interface for Hyperspectral Analysis Project
Part of the programmer_interfaces package

This module provides an enhanced code browser with syntax highlighting,
class/function navigation, and search functionality for developers.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import os
import subprocess
import sys
import ast


class CodeParser:
    """Parse Python files to extract classes and functions"""

    @staticmethod
    def parse_python_file(file_path):
        """Extract classes and functions from a Python file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            tree = ast.parse(content)
            items = []

            # First pass: collect all top-level nodes
            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    # Get class methods
                    methods = []
                    for item in node.body:
                        if isinstance(item, ast.FunctionDef):
                            # Get function parameters
                            args = []
                            try:
                                args = [arg.arg for arg in item.args.args]
                            except:
                                args = ['...']  # fallback for complex args
                            params = f"({', '.join(args)})" if args else "()"
                            methods.append({
                                'name': item.name,
                                'type': 'method',
                                'line': item.lineno,
                                'params': params
                            })

                    items.append({
                        'name': node.name,
                        'type': 'class',
                        'line': node.lineno,
                        'methods': methods
                    })

                elif isinstance(node, ast.FunctionDef):
                    # Top-level function
                    args = []
                    try:
                        args = [arg.arg for arg in node.args.args]
                    except:
                        args = ['...']  # fallback for complex args
                    params = f"({', '.join(args)})" if args else "()"
                    items.append({
                        'name': node.name,
                        'type': 'function',
                        'line': node.lineno,
                        'params': params
                    })

            return items

        except Exception as e:
            print(f"Error parsing {file_path}: {e}")
            return []


class CodeNavigatorInterface:
    """Enhanced Code Navigator Interface for Programmers"""

    def __init__(self, root, project_path=None):
        self.root = root
        self.root.title("Code Navigator - Hyperspectral Analysis Project")
        # self.root.geometry("1400x900")

        # Start maximized
        try:
            self.root.state('zoomed')   # Windows / some Linux
        except:
            w, h = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            self.root.geometry(f"{w}x{h}+0+0")

        # Smart project path detection
        self.project_path = project_path or self.find_project_root()
        print(f"Detected project root: {self.project_path}")

        # Store file paths and line numbers separately
        self.item_data = {}  # item_id -> {'file_path': path, 'line_number': line}

        self.parser = CodeParser()
        self.search_results = []

        self.setup_ui()
        self.load_project_tree()

    def find_project_root(self):
        """Smart detection of project root directory"""
        # Start from the script's directory
        script_dir = os.path.dirname(os.path.abspath(__file__))

        # Look for key project indicators
        project_indicators = [
            'main_launchers',
            'doctor_interfaces',
            'researcher_interfaces',
            'src'
        ]

        # Check current script directory first
        current_dir = script_dir
        if self.has_project_structure(current_dir, project_indicators):
            return current_dir

        # Check parent directory
        parent_dir = os.path.dirname(script_dir)
        if self.has_project_structure(parent_dir, project_indicators):
            return parent_dir

        # Check if we're inside the project (script in subdirectory)
        # Look for a directory that contains the project structure
        for root, dirs, files in os.walk(parent_dir):
            if self.has_project_structure(root, project_indicators):
                return root

        # Fallback to current working directory
        cwd = os.getcwd()
        if self.has_project_structure(cwd, project_indicators):
            return cwd

        # Last resort - use script directory
        return script_dir

    def has_project_structure(self, path, indicators):
        """Check if a directory has the expected project structure"""
        try:
            contents = os.listdir(path)
            # Check if at least 2 of the key directories exist
            found_indicators = sum(
                1 for indicator in indicators if indicator in contents)
            return found_indicators >= 2
        except:
            return False

    def setup_ui(self):
        """Create the enhanced UI layout"""
        # Main container
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Title
        title_label = ttk.Label(main_frame, text="BioSpectraX Code Navigator - Programmer Interface",
                                font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 10))

        # Project path display
        path_label = ttk.Label(main_frame, text=f"Project: {self.project_path}",
                               font=("Arial", 10), foreground="gray")
        path_label.pack(pady=(0, 5))

        # Search frame
        search_frame = ttk.Frame(main_frame)
        search_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(search_frame, text="Search:").pack(side=tk.LEFT, padx=(0, 5))
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(
            search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=(0, 5))
        self.search_entry.bind('<KeyRelease>', self.on_search)

        ttk.Button(search_frame, text="Clear",
                   command=self.clear_search).pack(side=tk.LEFT, padx=5)

        # Filter options
        filter_frame = ttk.Frame(search_frame)
        filter_frame.pack(side=tk.RIGHT)

        self.show_classes = tk.BooleanVar(value=True)
        self.show_functions = tk.BooleanVar(value=True)

        ttk.Checkbutton(filter_frame, text="Classes", variable=self.show_classes,
                        command=self.apply_filters).pack(side=tk.LEFT, padx=2)
        ttk.Checkbutton(filter_frame, text="Functions", variable=self.show_functions,
                        command=self.apply_filters).pack(side=tk.LEFT, padx=2)

        # Create paned window
        paned = ttk.PanedWindow(main_frame, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        # Left panel - Enhanced file tree
        left_frame = ttk.Frame(paned)
        paned.add(left_frame, weight=1)

        ttk.Label(left_frame, text="Project Structure",
                  font=("Arial", 12, "bold")).pack(pady=(0, 5))

        # Tree frame with scrollbars
        tree_frame = ttk.Frame(left_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(tree_frame, selectmode='extended')

        # Add columns for additional info
        self.tree['columns'] = ('type', 'line')
        self.tree.column('#0', width=300, minwidth=200)
        self.tree.column('type', width=80, minwidth=60)
        self.tree.column('line', width=60, minwidth=40)

        self.tree.heading('#0', text='Name', anchor='w')
        self.tree.heading('type', text='Type', anchor='w')
        self.tree.heading('line', text='Line', anchor='w')

        # Scrollbars
        tree_v_scroll = ttk.Scrollbar(
            tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        tree_h_scroll = ttk.Scrollbar(
            tree_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=tree_v_scroll.set,
                            xscrollcommand=tree_h_scroll.set)

        self.tree.grid(row=0, column=0, sticky='nsew')
        tree_v_scroll.grid(row=0, column=1, sticky='ns')
        tree_h_scroll.grid(row=1, column=0, sticky='ew')

        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        # Bind tree events
        self.tree.bind('<<TreeviewSelect>>', self.on_tree_select)
        self.tree.bind('<Double-1>', self.on_tree_double_click)

        # Right panel - File content and actions
        right_frame = ttk.Frame(paned)
        paned.add(right_frame, weight=2)

        # File info and actions
        info_frame = ttk.Frame(right_frame)
        info_frame.pack(fill=tk.X, pady=(0, 10))

        self.file_label = ttk.Label(info_frame, text="Select a file or function to view",
                                    font=("Arial", 12, "bold"))
        self.file_label.pack(side=tk.LEFT)

        # Quick action buttons - only show if files exist
        button_frame = ttk.Frame(info_frame)
        button_frame.pack(side=tk.RIGHT)

        # Check if launchers exist before creating buttons
        doctor_launcher = os.path.join(
            self.project_path, "main_launchers", "launch_doctor_gui.py")
        researcher_launcher = os.path.join(
            self.project_path, "main_launchers", "launch_researcher.py")

        if os.path.exists(doctor_launcher):
            ttk.Button(button_frame, text="Run Doctor GUI",
                       command=self.run_doctor_gui).pack(side=tk.LEFT, padx=2)

        if os.path.exists(researcher_launcher):
            ttk.Button(button_frame, text="Run Researcher",
                       command=self.run_researcher).pack(side=tk.LEFT, padx=2)

        ttk.Button(button_frame, text="Open in Editor",
                   command=self.open_in_editor).pack(side=tk.LEFT, padx=2)
        ttk.Button(button_frame, text="Jump to Line",
                   command=self.jump_to_line).pack(side=tk.LEFT, padx=2)

        # File content viewer
        self.text_area = scrolledtext.ScrolledText(right_frame, wrap=tk.NONE,
                                                   font=("Consolas", 10))
        self.text_area.pack(fill=tk.BOTH, expand=True)

        # Status bar
        self.status_var = tk.StringVar()
        self.status_var.set("Ready - Code Navigator Interface")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var,
                               relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(fill=tk.X, pady=(5, 0))

    def load_project_tree(self):
        """Load the enhanced project structure"""
        if not os.path.exists(self.project_path):
            self.status_var.set(f"Project path not found: {self.project_path}")
            return

        # Clear existing tree
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.item_data.clear()

        # Add project root
        root_item = self.tree.insert('', 'end', text=f"{os.path.basename(self.project_path)}",
                                     values=['project', ''], open=True)
        self.item_data[root_item] = {
            'file_path': self.project_path, 'line_number': None}

        # Add directories and files with code structure
        self.add_enhanced_tree_items(root_item, self.project_path)

        self.status_var.set(f"Loaded project structure: {self.project_path}")

    def add_enhanced_tree_items(self, parent, path):
        """Recursively add items with code structure"""
        try:
            items = sorted(os.listdir(path))

            # Add directories first
            for item in items:
                if item.startswith('.') or item == '__pycache__':
                    continue

                item_path = os.path.join(path, item)

                if os.path.isdir(item_path):
                    dir_item = self.tree.insert(parent, 'end', text=f"{item}",
                                                values=['directory', ''], open=False)
                    self.item_data[dir_item] = {
                        'file_path': item_path, 'line_number': None}
                    self.add_enhanced_tree_items(dir_item, item_path)

            # Add files with code structure
            for item in items:
                if item.startswith('.') or item == '__pycache__':
                    continue

                item_path = os.path.join(path, item)

                if os.path.isfile(item_path):
                    if item.endswith('.py'):
                        # Python file - add with code structure
                        file_item = self.tree.insert(parent, 'end', text=f"{item}",
                                                     values=['python_file', ''], open=False)
                        self.item_data[file_item] = {
                            'file_path': item_path, 'line_number': None}

                        # Parse and add classes/functions
                        code_items = self.parser.parse_python_file(item_path)

                        for code_item in code_items:
                            if code_item['type'] == 'class':
                                class_text = f"{code_item['name']}"
                                class_node = self.tree.insert(file_item, 'end', text=class_text,
                                                              values=['class', code_item['line']], open=False)
                                self.item_data[class_node] = {
                                    'file_path': item_path, 'line_number': code_item['line']}

                                # Add methods
                                for method in code_item['methods']:
                                    method_text = f"{method['name']}{method['params']}"
                                    method_node = self.tree.insert(class_node, 'end', text=method_text,
                                                                   values=['method', method['line']], open=False)
                                    self.item_data[method_node] = {
                                        'file_path': item_path, 'line_number': method['line']}

                            elif code_item['type'] == 'function':
                                func_text = f"🔧 {code_item['name']}{code_item['params']}"
                                func_node = self.tree.insert(file_item, 'end', text=func_text,
                                                             values=['function', code_item['line']], open=False)
                                self.item_data[func_node] = {
                                    'file_path': item_path, 'line_number': code_item['line']}
                    else:
                        # Other file types
                        icon = ""
                        file_item = self.tree.insert(parent, 'end', text=f"{icon} {item}",
                                                     values=['file', ''], open=False)
                        self.item_data[file_item] = {
                            'file_path': item_path, 'line_number': None}

        except PermissionError:
            pass
        except Exception as e:
            print(f"Error processing directory {path}: {e}")

    def on_tree_select(self, event):
        """Handle tree selection"""
        selection = self.tree.selection()
        if not selection:
            return

        item = selection[0]
        item_info = self.item_data.get(item, {})
        file_path = item_info.get('file_path')
        item_type = self.tree.item(item, 'values')[
            0] if self.tree.item(item, 'values') else ''

        if file_path and os.path.isfile(file_path):
            self.load_file_content(file_path, item)
        elif item_type == 'directory':
            self.file_label.config(
                text=f"Directory: {os.path.basename(file_path)}")
            self.text_area.delete(1.0, tk.END)

    def on_tree_double_click(self, event):
        """Handle double-click to jump to specific line"""
        self.jump_to_line()

    def jump_to_line(self):
        """Jump to specific line in code"""
        selection = self.tree.selection()
        if not selection:
            return

        item = selection[0]
        item_info = self.item_data.get(item, {})
        line_number = item_info.get('line_number')

        if line_number:
            try:
                line_num = int(line_number)
                # Highlight the line
                self.text_area.tag_remove('highlight', 1.0, tk.END)
                line_start = f"{line_num}.0"
                line_end = f"{line_num}.end"
                self.text_area.tag_add('highlight', line_start, line_end)
                self.text_area.tag_configure('highlight', background='yellow')

                # Scroll to the line
                self.text_area.see(line_start)
                self.status_var.set(f"Jumped to line {line_num}")
            except ValueError:
                pass

    def load_file_content(self, file_path, tree_item=None):
        """Load and display file content"""
        try:
            item_text = self.tree.item(
                tree_item, 'text') if tree_item else os.path.basename(file_path)
            self.file_label.config(text=f"File: {item_text}")

            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            self.text_area.delete(1.0, tk.END)
            self.text_area.insert(1.0, content)

            # Apply syntax highlighting
            if file_path.endswith('.py'):
                self.apply_enhanced_highlighting()

            self.status_var.set(f"Loaded: {file_path}")
            self.current_file = file_path

        except Exception as e:
            messagebox.showerror("Error", f"Could not load file: {str(e)}")

    def apply_enhanced_highlighting(self):
        """Apply enhanced syntax highlighting"""
        # Configure tags
        self.text_area.tag_configure(
            "keyword", foreground="blue", font=("Consolas", 10, "bold"))
        self.text_area.tag_configure("string", foreground="green")
        self.text_area.tag_configure(
            "comment", foreground="gray", font=("Consolas", 10, "italic"))
        self.text_area.tag_configure(
            "class_def", foreground="purple", font=("Consolas", 10, "bold"))
        self.text_area.tag_configure(
            "function_def", foreground="orange", font=("Consolas", 10, "bold"))

        content = self.text_area.get(1.0, tk.END)
        lines = content.split('\n')

        for i, line in enumerate(lines):
            line_start = f"{i+1}.0"

            # Highlight class and function definitions
            if line.strip().startswith('class '):
                self.text_area.tag_add("class_def", line_start, f"{i+1}.end")
            elif line.strip().startswith('def '):
                self.text_area.tag_add(
                    "function_def", line_start, f"{i+1}.end")

            # Highlight keywords
            keywords = ['import', 'from', 'if', 'else', 'elif', 'for', 'while',
                        'try', 'except', 'return', 'True', 'False', 'None', 'and', 'or', 'not']

            for keyword in keywords:
                start = 0
                while True:
                    pos = line.find(keyword, start)
                    if pos == -1:
                        break
                    if (pos == 0 or not line[pos-1].isalnum()) and \
                       (pos + len(keyword) >= len(line) or not line[pos + len(keyword)].isalnum()):
                        start_idx = f"{i+1}.{pos}"
                        end_idx = f"{i+1}.{pos + len(keyword)}"
                        self.text_area.tag_add("keyword", start_idx, end_idx)
                    start = pos + 1

            # Highlight comments
            if '#' in line:
                comment_pos = line.find('#')
                start_idx = f"{i+1}.{comment_pos}"
                end_idx = f"{i+1}.{len(line)}"
                self.text_area.tag_add("comment", start_idx, end_idx)

    def on_search(self, event=None):
        """Handle search functionality"""
        search_term = self.search_var.get().lower()
        if not search_term:
            self.clear_search()
            return

        # Search through tree items
        self.search_in_tree('', search_term)

    def search_in_tree(self, parent, search_term):
        """Recursively search through tree items"""
        for item in self.tree.get_children(parent):
            item_text = self.tree.item(item, 'text').lower()

            if search_term in item_text:
                # Expand parent to show match
                parent_item = self.tree.parent(item)
                while parent_item:
                    self.tree.item(parent_item, open=True)
                    parent_item = self.tree.parent(parent_item)

            # Search in children
            self.search_in_tree(item, search_term)

    def clear_search(self):
        """Clear search results"""
        self.search_var.set('')

    def apply_filters(self):
        """Apply class/function filters"""
        filters = []
        if self.show_classes.get():
            filters.append("classes")
        if self.show_functions.get():
            filters.append("functions")

        self.status_var.set(
            f"Showing: {', '.join(filters) if filters else 'nothing'}")

    def run_doctor_gui(self):
        """Run the doctor GUI launcher"""
        try:
            launcher_path = os.path.join(
                self.project_path, "main_launchers", "launch_doctor_gui.py")
            if os.path.exists(launcher_path):
                subprocess.Popen(
                    [sys.executable, launcher_path], cwd=self.project_path)
                self.status_var.set("Started Doctor GUI")
            else:
                messagebox.showwarning(
                    "Warning", f"Doctor GUI launcher not found")
        except Exception as e:
            messagebox.showerror(
                "Error", f"Could not run Doctor GUI: {str(e)}")

    def run_researcher(self):
        """Run the researcher launcher"""
        try:
            launcher_path = os.path.join(
                self.project_path, "main_launchers", "launch_researcher.py")
            if os.path.exists(launcher_path):
                subprocess.Popen(
                    [sys.executable, launcher_path], cwd=self.project_path)
                self.status_var.set("Started Researcher Interface")
            else:
                messagebox.showwarning(
                    "Warning", f"Researcher launcher not found")
        except Exception as e:
            messagebox.showerror(
                "Error", f"Could not run Researcher: {str(e)}")

    def open_in_editor(self):
        """Open current file in external editor"""
        if hasattr(self, 'current_file'):
            try:
                if sys.platform.startswith('win'):
                    os.startfile(self.current_file)
                elif sys.platform.startswith('darwin'):
                    subprocess.run(['open', self.current_file])
                else:
                    subprocess.run(['xdg-open', self.current_file])
                self.status_var.set(
                    f"Opened {self.current_file} in external editor")
            except Exception as e:
                messagebox.showerror("Error", f"Could not open file: {str(e)}")
        else:
            messagebox.showinfo("Info", "Please select a file first")


def main():
    """Main function for standalone execution"""
    root = tk.Tk()
    app = CodeNavigatorInterface(root)
    root.mainloop()


if __name__ == "__main__":
    main()
