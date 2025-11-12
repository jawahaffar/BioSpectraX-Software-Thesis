import tkinter as tk
from tkinter import messagebox
import os
import sys
import subprocess


class AuthenticationManager:
    """Handles user authentication and role management"""

    def __init__(self):
        # Simple role-based authentication
        self.credentials = {
            'doctor': 'doctor',
            'researcher': 'researcher',
            'programmer': 'admin'
        }

        # Admin password for full access
        self.admin_password = 'admin'

    def authenticate(self, role, password):
        """Authenticate user based on role and password"""
        if role in self.credentials:
            if password == self.credentials[role]:
                return True, role
            elif password == self.admin_password:
                return True, 'admin'  # Admin access
        return False, None

    def get_access_level(self, role, password):
        """Determine access level based on authentication"""
        is_valid, auth_role = self.authenticate(role, password)
        if not is_valid:
            return None

        if auth_role == 'admin':
            return 'admin'  # Full access
        else:
            return role  # Role-specific access


class LoginInterface:
    """Beautiful and fully resizable login interface"""

    def __init__(self, root):
        self.root = root
        self.root.title("Hyperspectral Analysis System")
        self.root.geometry("650x600")

        # IMPORTANT: Make it resizable like any normal app!
        self.root.resizable(True, True)

        # Set minimum size so it doesn't get too small
        self.root.minsize(900, 650)

        # Modern gradient background
        self.root.configure(bg='#667eea')

        # Center the window
        self.center_window()

        # Initialize authentication manager
        self.auth_manager = AuthenticationManager()

        # Project path detection
        self.project_path = self.find_project_root()

        self.setup_ui()

    def center_window(self):
        """Center the login window on screen"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

    def find_project_root(self):
        """Find the project root directory"""
        script_dir = os.path.dirname(os.path.abspath(__file__))

        # Look for key project indicators
        project_indicators = ['main_launchers',
                              'doctor_interfaces', 'researcher_interfaces', 'src']

        # Check current directory and parent directories
        current_dir = script_dir
        for _ in range(3):  # Check up to 3 levels up
            if self.has_project_structure(current_dir, project_indicators):
                return current_dir
            current_dir = os.path.dirname(current_dir)

        return script_dir  # Fallback

    def has_project_structure(self, path, indicators):
        """Check if directory has project structure"""
        try:
            contents = os.listdir(path)
            found = sum(1 for indicator in indicators if indicator in contents)
            return found >= 2
        except:
            return False

    def create_card(self, parent, bg_color='white', border_color='#e1e8ed'):
        """Create a modern card-style frame"""
        card = tk.Frame(parent, bg=bg_color, relief='solid', bd=1)
        card.configure(highlightbackground=border_color, highlightthickness=1)
        return card

    def setup_ui(self):
        """Create the beautiful and resizable login interface"""
        # Create main scrollable frame
        canvas = tk.Canvas(self.root, bg='#667eea', highlightthickness=0)

        # Pack canvas and scrollbar
        canvas.pack(side="left", fill="both", expand=True)

        main_frame = tk.Frame(canvas, bg='#667eea')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=10)

        # Configure grid for proper centering with equal margins
        main_frame.grid_columnconfigure(0, weight=1)    # Left margin
        main_frame.grid_columnconfigure(
            1, weight=2, minsize=350)  # Left column
        main_frame.grid_columnconfigure(
            2, weight=0, minsize=20)   # Gap between columns
        main_frame.grid_columnconfigure(
            3, weight=2, minsize=350)  # Right column
        # Right margin (equal to left)
        main_frame.grid_columnconfigure(4, weight=1)

        # IMPORTANT: Configure row to expand vertically
        main_frame.grid_rowconfigure(0, weight=1)

        # Create a container frame for left column
        left_container = tk.Frame(main_frame, bg='#667eea')
        left_container.grid(row=0, column=1, sticky="nsew", pady=10)
        left_container.grid_rowconfigure(0, weight=1)  # Top spacer
        left_container.grid_rowconfigure(1, weight=0)  # Content
        left_container.grid_rowconfigure(2, weight=1)  # Bottom spacer
        left_container.grid_columnconfigure(
            0, weight=1)  # Horizontal centering

        # Place left_column in the container
        left_column = tk.Frame(left_container, bg='#667eea')
        left_column.grid(row=1, column=0)

        right_container = tk.Frame(main_frame, bg='#667eea')
        right_container.grid(row=0, column=3, sticky="nsew", pady=10)
        right_container.grid_rowconfigure(0, weight=1)  # Top spacer
        right_container.grid_rowconfigure(
            1, weight=0)  # Content (do NOT expand)
        right_container.grid_rowconfigure(2, weight=1)  # Bottom spacer
        right_container.grid_columnconfigure(
            0, weight=1)  # Horizontal centering
        # Right column (fixed width, full height)
        right_column = tk.Frame(right_container, bg='#667eea')
        right_column.grid(row=1, column=0)  # no sticky so it stays centered

        # LEFT COLUMN - Use pack instead of place for better control
        # Header card (top)
        header_card = self.create_card(left_column, bg_color='white')
        header_card.pack(fill=tk.X, pady=(0, 0))

        # Header content
        header_frame = tk.Frame(header_card, bg='white')
        header_frame.pack(fill=tk.X, pady=10)

        # Logo/Icon area
        logo_frame = tk.Frame(header_frame, bg='#667eea', width=70, height=70)
        logo_frame.pack(pady=(0, 10))
        logo_frame.pack_propagate(False)

        logo_label = tk.Label(logo_frame, text="🔬", font=('Arial', 35),
                              fg='white', bg='#667eea')
        logo_label.pack(expand=True)

        # Title
        title_label = tk.Label(header_frame, text="BioSpectraX",
                               font=('Arial', 22, 'bold'), fg='#2c3e50', bg='white')
        title_label.pack()

        subtitle_label = tk.Label(header_frame, text="Secure Authentication Portal",
                                  font=('Arial', 11), fg='#7f8c8d', bg='white')
        subtitle_label.pack(pady=(5, 0))

        # Footer card with credentials (directly below, no space)
        footer_card = self.create_card(
            left_column, bg_color='white', border_color='white')
        footer_card.pack(fill=tk.X, pady=(0, 0))

        footer_frame = tk.Frame(footer_card, bg='white')
        footer_frame.pack(fill=tk.X, pady=10)

        footer_title = tk.Label(footer_frame, text="Default Credentials",
                                font=('Arial', 11, 'bold'), fg='#0c5460', bg='white')
        footer_title.pack()

        creds_frame = tk.Frame(footer_frame, bg='white')
        creds_frame.pack(padx=5, pady=(0, 0))

        credentials = [
            ("Doctor", "doctor", "#e74c3c"),
            ("Researcher", "researcher", "#f39c12"),
            ("Admin", "admin", "#9b59b6")
        ]

        for i, (role, password, color) in enumerate(credentials):
            if i > 0:
                sep_label = tk.Label(creds_frame, text=" | ",
                                     font=('Arial', 10), fg='#6c757d', bg='white')
                sep_label.pack(side=tk.LEFT)

            cred_label = tk.Label(creds_frame, text=f"{role}: {password}",
                                  font=('Arial', 10, 'bold'), fg=color, bg='white')
            cred_label.pack(side=tk.LEFT)

        # RIGHT COLUMN - Main content card with role selection and password
        content_card = self.create_card(right_column, bg_color='white')
        content_card.pack(fill=tk.BOTH, expand=True)

        content_frame = tk.Frame(content_card, bg='white')
        content_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=25)

        # Role selection section
        role_section = tk.Frame(content_frame, bg='white')
        role_section.pack(fill=tk.X, pady=(0, 25))

        role_title = tk.Label(role_section, text="Select Your Role",
                              font=('Arial', 15, 'bold'), fg='#2c3e50', bg='white')
        role_title.pack(anchor='w', pady=(0, 12))

        # Role cards container
        roles_container = tk.Frame(role_section, bg='white')
        roles_container.pack(fill=tk.X)

        self.selected_role = tk.StringVar(value="doctor")

        # Beautiful role cards
        roles = [
            ("doctor", "", "Doctor", "Medical Analysis Interface", "#e74c3c"),
            ("researcher", "", "Researcher", "Research Tools & Data", "#f39c12"),
            ("programmer", "", "Programmer", "Code Navigator & Admin", "#9b59b6")
        ]

        for role_id, icon, title, desc, color in roles:
            # Role card
            role_card = self.create_card(
                roles_container, bg_color='#f8f9fa', border_color=color)
            role_card.pack(fill=tk.X, pady=4)

            # Role content
            role_content = tk.Frame(role_card, bg='#f8f9fa')
            role_content.pack(fill=tk.X, padx=12, pady=10)

            # Left side - radio button and icon
            left_frame = tk.Frame(role_content, bg='#f8f9fa')
            left_frame.pack(side=tk.LEFT, fill=tk.Y)

            role_radio = tk.Radiobutton(left_frame, variable=self.selected_role, value=role_id,
                                        bg='#f8f9fa', activebackground='#f8f9fa',
                                        selectcolor='white', font=('Arial', 11))
            role_radio.pack(side=tk.LEFT)

            icon_label = tk.Label(left_frame, text=icon, font=('Arial', 18),
                                  bg='#f8f9fa')
            icon_label.pack(side=tk.LEFT, padx=(8, 12))

            # Right side - title and description
            right_frame = tk.Frame(role_content, bg='#f8f9fa')
            right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

            title_label = tk.Label(right_frame, text=title,
                                   font=('Arial', 13, 'bold'), fg=color, bg='#f8f9fa')
            title_label.pack(anchor='w')

            desc_label = tk.Label(right_frame, text=desc,
                                  font=('Arial', 9), fg='#6c757d', bg='#f8f9fa')
            desc_label.pack(anchor='w')

        # Password section
        password_section = tk.Frame(content_frame, bg='white')
        password_section.pack(fill=tk.X, pady=(0, 25))

        password_title = tk.Label(password_section, text="Enter Password",
                                  font=('Arial', 15, 'bold'), fg='#2c3e50', bg='white')
        password_title.pack(anchor='w', pady=(0, 12))

        # Password input card
        password_card = self.create_card(
            password_section, bg_color='#f8f9fa', border_color='#dee2e6')
        password_card.pack(fill=tk.X)

        password_content = tk.Frame(password_card, bg='#f8f9fa')
        password_content.pack(fill=tk.X, padx=20, pady=18)

        # Password entry - SIMPLE AND FUNCTIONAL
        self.password_var = tk.StringVar()
        self.password_entry = tk.Entry(password_content, textvariable=self.password_var,
                                       show="*", font=('Arial', 15), width=30,
                                       bg='white', fg='#2c3e50', relief='solid', bd=2,
                                       insertbackground='#667eea', insertwidth=3)
        self.password_entry.pack(pady=(0, 12))
        self.password_entry.bind('<Return>', lambda e: self.login())

        # Show password option
        checkbox_frame = tk.Frame(password_content, bg='#f8f9fa')
        checkbox_frame.pack()

        self.show_password = tk.BooleanVar()
        self.show_check = tk.Checkbutton(checkbox_frame, text="Show password",
                                         variable=self.show_password, command=self.toggle_password,
                                         font=('Arial', 9), fg='#6c757d', bg='#f8f9fa',
                                         selectcolor='#f8f9fa', activebackground='#f8f9fa')
        self.show_check.pack()

        # Login button section
        button_section = tk.Frame(content_frame, bg='white')
        button_section.pack(fill=tk.X, pady=(0, 15))

        # Beautiful login button
        login_button = tk.Button(button_section, text="LOGIN", command=self.login,
                                 font=('Arial', 15, 'bold'), fg='white', bg='#667eea',
                                 relief='flat', bd=0, pady=12, width=25,
                                 activebackground='#764ba2', activeforeground='white',
                                 cursor='hand2')
        login_button.pack()

        # Add hover effect
        def on_enter(e):
            login_button.config(bg='#764ba2')

        def on_leave(e):
            login_button.config(bg='#667eea')

        login_button.bind("<Enter>", on_enter)
        login_button.bind("<Leave>", on_leave)

        # Set focus to password entry
        self.root.after(100, lambda: self.password_entry.focus_set())

        # Bind mouse wheel to canvas for scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

    def toggle_password(self):
        """Toggle password visibility"""
        if self.show_password.get():
            self.password_entry.config(show="")
        else:
            self.password_entry.config(show="*")

    def login(self):
        """Handle login attempt"""
        role = self.selected_role.get()
        password = self.password_var.get().strip()

        if not password:
            messagebox.showwarning("Warning", "Please enter a password")
            self.password_entry.focus_set()
            return

        # Authenticate user
        access_level = self.auth_manager.get_access_level(role, password)

        if access_level is None:
            messagebox.showerror("Login Failed",
                                 f"Invalid password for {role.title()} role")
            self.password_var.set("")  # Clear password
            self.password_entry.focus_set()
            return

        # Successful login
        self.handle_successful_login(role, access_level)

    def handle_successful_login(self, role, access_level):
        """Handle successful login based on role and access level"""
        print(f"Login successful: Role={role}, Access={access_level}")

        if access_level == 'admin':
            # Admin access - show admin menu
            self.show_admin_menu(role)
        else:
            # Regular access - launch specific interface
            self.launch_interface(role)

    def show_admin_menu(self, original_role):
        """Show beautiful admin menu"""
        # Hide login window
        self.root.withdraw()

        # Create admin menu window - ALSO RESIZABLE!
        admin_window = tk.Toplevel(self.root)
        admin_window.title("Administrator Control Panel")
        admin_window.geometry("500x450")
        admin_window.resizable(True, True)  # Admin window is also resizable!
        admin_window.minsize(400, 350)
        admin_window.configure(bg='#2c3e50')

        # Center admin window
        admin_window.update_idletasks()
        x = (admin_window.winfo_screenwidth() // 2) - (250)
        y = (admin_window.winfo_screenheight() // 2) - (225)
        admin_window.geometry(f'500x450+{x}+{y}')

        # Admin content
        main_frame = tk.Frame(admin_window, bg='#2c3e50')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=30)

        # Header
        header_frame = tk.Frame(
            main_frame, bg='#34495e', relief='raised', bd=2)
        header_frame.pack(fill=tk.X, pady=(0, 25))

        title_label = tk.Label(header_frame, text="Administrator Access",
                               font=('Arial', 18, 'bold'), fg='#ecf0f1', bg='#34495e')
        title_label.pack(pady=(0, 15))

        subtitle_label = tk.Label(main_frame, text="Select interface to launch:",
                                  font=('Arial', 12), fg='#bdc3c7', bg='#2c3e50')
        subtitle_label.pack(pady=(0, 20))

        # Interface buttons
        interfaces = [
            ("Doctor Interface", lambda: self.launch_interface_from_admin(
                "doctor", admin_window), "#e74c3c"),
            ("Researcher Interface", lambda: self.launch_interface_from_admin(
                "researcher", admin_window), "#f39c12"),
            ("Code Navigator", lambda: self.launch_interface_from_admin(
                "programmer", admin_window), "#9b59b6")
        ]

        for text, command, color in interfaces:
            btn_frame = tk.Frame(main_frame, bg=color, relief='raised', bd=2)
            btn_frame.pack(fill=tk.X, pady=6)

            btn = tk.Button(btn_frame, text=text, command=command,
                            font=('Arial', 12, 'bold'), fg='white', bg=color,
                            relief='flat', bd=0, pady=12,
                            activebackground=color, activeforeground='white',
                            cursor='hand2')
            btn.pack(fill=tk.X)

        # Logout button
        logout_frame = tk.Frame(
            main_frame, bg='#95a5a6', relief='raised', bd=2)
        logout_frame.pack(fill=tk.X, pady=(20, 0))

        logout_btn = tk.Button(logout_frame, text="🚪 Logout",
                               command=lambda: self.logout(admin_window),
                               font=('Arial', 12, 'bold'), fg='white', bg='#95a5a6',
                               relief='flat', bd=0, pady=12,
                               activebackground='#7f8c8d', activeforeground='white',
                               cursor='hand2')
        logout_btn.pack(fill=tk.X)

        # Handle window close
        admin_window.protocol("WM_DELETE_WINDOW",
                              lambda: self.logout(admin_window))

    def launch_interface_from_admin(self, interface_type, admin_window):
        """Launch interface from admin menu"""
        admin_window.destroy()
        self.launch_interface(interface_type)

    def launch_interface(self, role):
        """Launch the appropriate interface based on role"""
        try:
            if role == "doctor":
                launcher_path = os.path.join(
                    self.project_path, "main_launchers", "launch_doctor_gui.py")
                interface_name = "Doctor Interface"
            elif role == "researcher":
                launcher_path = os.path.join(
                    self.project_path, "main_launchers", "launch_researcher.py")
                interface_name = "Researcher Interface"
            elif role == "programmer":
                launcher_path = os.path.join(
                    self.project_path, "main_launchers", "launch_code_navigator.py")
                interface_name = "Code Navigator"
            else:
                messagebox.showerror("Error", f"Unknown role: {role}")
                return

            if os.path.exists(launcher_path):
                self.root.withdraw()

                print(f"Launching {interface_name}...")
                process = subprocess.Popen(
                    [sys.executable, launcher_path], cwd=self.project_path)

                # Monitor the process and show login when it closes
                self.monitor_process(process, interface_name)

            else:
                messagebox.showerror("Error",
                                     f"{interface_name} launcher not found at:\n{launcher_path}")

        except Exception as e:
            messagebox.showerror(
                "Error", f"Failed to launch {interface_name}:\n{str(e)}")

    def monitor_process(self, process, interface_name):
        """Monitor the launched process and return to login when it closes"""
        def check_process():
            if process.poll() is not None:  # Process has terminated
                print(f"{interface_name} closed, returning to login...")
                # Show login window again
                self.root.deiconify()
                # Clear password for security
                self.password_var.set("")
                self.password_entry.focus_set()
                self.show_check.set
                self.password_entry.config(show="*")
            else:
                # Check again in 1 second
                self.root.after(1000, check_process)

        # Start monitoring
        check_process()

    def logout(self, window):
        """Handle logout"""
        window.destroy()
        self.root.deiconify()  # Show login window again
        self.password_var.set("")  # Clear password
        self.password_entry.focus_set()


def main():
    """Main entry point"""
    root = tk.Tk()

    app = LoginInterface(root)
    root.mainloop()


if __name__ == "__main__":
    main()
