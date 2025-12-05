import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
import json
from typing import Dict, Any, List
from config_manager import ConfigManager
from process_document import process_folder_to_pkl
import subprocess
import glob
import requests
import webbrowser
import os
from tkinter import filedialog


class ScrollableFrame(ttk.Frame):
    def __init__(self, container, *args, **kwargs):
        super().__init__(container, *args, **kwargs)
       
        # Create a canvas and scrollbar
        self.canvas = tk.Canvas(self, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
       
        # Create the scrollable frame
        self.scrollable_frame = ttk.Frame(self.canvas)
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all"), 
                width=e.width  # Add this to maintain full width
            )
        )
       
        # Add the frame to the canvas
        self.canvas_frame = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw", width=container.winfo_width())
       
        # Configure the canvas
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
       
        # Pack the widgets with expand and fill
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
       
        # Bind mouse wheel
        self.bind_mouse_wheel()
       
        # Handle canvas resizing
        self.canvas.bind('<Configure>', self.on_canvas_configure)
       
    def on_canvas_configure(self, event):
        # Update the width of the canvas window to match the canvas width
        self.canvas.itemconfig(self.canvas_frame, width=event.width)
       
    def bind_mouse_wheel(self):
        def _on_mousewheel(event):
            self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        self.canvas.bind_all("<MouseWheel>", _on_mousewheel)
       
    def unbind_mouse_wheel(self):
        self.canvas.unbind_all("<MouseWheel>")

class ConfigApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("General Application Setup")
        self.root.geometry("600x800")

        # Initialize with default config or load existing
        saved_config = ConfigManager.load_config()
        
        # Default configuration
        self.config = saved_config if saved_config else {
            "llm_models": {
                "default": "",
                "temperature": 0.2,
                "k_value": 5,
            },
            "mysql": {
                "user": "root", 
                "host": "localhost",
                "port": "3306",
                "password": "Your Password",
            },
            "mysql_database": {
                "schema": "",
                "Science_table": "",
                "Apologetic_table": "",
                "Ethic_table": "",
                "Marriage_table":""
            },
            "processed_pkl_file": {
                "Science_pkl_file": "",
                "Apologetic_pkl_file": "",
                "Ethic_pkl_file": "",
                "Marriage_pkl_file":""
            },
            "file_name": {
                "Science_file_read": "",
                "Apologetic_file_read": "",
                "Ethic_file_read": "",
                "Marriage_file_read":""
            }
        }

        self.mysql_connection = None
        self.mysql_entries = {}

        self.create_menu_bar()

        # For MySQL Schema and Table Page
        self.connection = None
        self.current_table = None
        self.current_schema = None
        self.admin_connection = None  

        self.setup_ui()
        
    def create_menu_bar(self):
        menu_bar = tk.Menu(self.root)
        self.root.config(menu=menu_bar)
        
        file_menu = tk.Menu(menu_bar, tearoff=0)
        menu_bar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Exit", command=self.quit_application)
        
        help_menu = tk.Menu(menu_bar, tearoff=0)
        menu_bar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="User Manual", command=self.open_user_manual)
        help_menu.add_separator()
        help_menu.add_command(label="About", command=self.show_about)

    def setup_ui(self):
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Main Page
        main_frame = ttk.Frame(notebook)
        notebook.add(main_frame, text="Main Page")
        self.create_main_page(main_frame)
        
        # Create PKL Page
        pkl_frame = ttk.Frame(notebook)
        notebook.add(pkl_frame, text="Create PKL Page")
        self.create_pkl_page(pkl_frame)

        # MySQL Connection Page
        mysql_frame = ttk.Frame(notebook)
        notebook.add(mysql_frame, text="Schema and Table Page")
        self.create_mysql_page(mysql_frame)

    def create_main_page(self, frame):
        # Create a scrollable frame
        scrollable_frame = ScrollableFrame(frame)
        scrollable_frame.pack(fill="both", expand=True)

        # MySQL Settings
        mysql_frame = ttk.LabelFrame(scrollable_frame.scrollable_frame, text="MySQL Settings")
        mysql_frame.pack(fill="x", padx=10, pady=10)
        self.create_mysql_settings(mysql_frame)

        # LLM Settings
        llm_frame = ttk.LabelFrame(scrollable_frame.scrollable_frame, text="LLM Settings")
        llm_frame.pack(fill="x", padx=10, pady=10)
        self.create_llm_settings(llm_frame)

        # File Settings
        file_frame = ttk.LabelFrame(scrollable_frame.scrollable_frame, text="File Settings")
        file_frame.pack(fill="x", padx=10, pady=10)
        self.create_file_settings(file_frame)

        # Start Button
        start_button = ttk.Button(scrollable_frame.scrollable_frame, text="Start", command=self.start_application)
        start_button.pack(pady=10)


    def create_pkl_page(self, frame):

        current_dir = os.path.dirname(os.path.abspath(__file__))
        main_folder=os.path.dirname(current_dir)
        pkl_folder = os.path.join(main_folder, 'PKL_File')

        # LabelFrame for Create PKL
        pkl_frame = ttk.LabelFrame(frame, text="Create PKL")
        pkl_frame.pack(fill="both", padx=10, pady=10, expand=True)
        
        # PKL File Name Entry
        ttk.Label(pkl_frame, text="PKL File Name").pack(anchor="w", padx=10, pady=5)
        self.pkl_file_name_entry = ttk.Entry(pkl_frame)
        self.pkl_file_name_entry.pack(fill="x", padx=10, pady=5)
        
        # Document Folder Selection
        ttk.Label(pkl_frame, text="Document Folder").pack(anchor="w", padx=10, pady=5)
        self.document_folder_path = tk.StringVar()  # Store selected folder path
        folder_frame = ttk.Frame(pkl_frame)
        folder_frame.pack(fill="x", padx=10, pady=5)
        
        # Entry to show selected folder
        self.document_folder_entry = ttk.Entry(folder_frame, textvariable=self.document_folder_path, state="readonly")
        self.document_folder_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        # Browse Button
        browse_button = ttk.Button(folder_frame, text="Browse", command=self.browse_document_folder)
        browse_button.pack(side="right")

        # Progress Label
        self.progress_label = ttk.Label(pkl_frame, text="Ready to create PKL file")
        self.progress_label.pack(padx=10, pady=5)
        
        # Create Button
        self.create_button = ttk.Button(pkl_frame, text="Create", command=self.create_pkl_file)
        self.create_button.pack(pady=10)

        # Delete PKL Section
        delete_section = ttk.LabelFrame(pkl_frame, text="Delete PKL")
        delete_section.pack(fill="x", padx=10, pady=10)
        
        self.delete_folder_path = tk.StringVar(value=pkl_folder)
        
        # PKL Files Dropdown
        ttk.Label(delete_section, text="Select PKL File to Delete").pack(anchor="w", padx=10, pady=5)
        self.pkl_files_var = tk.StringVar()
        self.pkl_files_dropdown = ttk.Combobox(delete_section, textvariable=self.pkl_files_var, state="readonly")
        self.pkl_files_dropdown.pack(fill="x", padx=10, pady=5)
        
        # Refresh Dropdown Button
        refresh_button = ttk.Button(delete_section, text="Refresh PKL List", command=self.refresh_pkl_files_list)
        refresh_button.pack(pady=5)
        
        # Delete Button
        delete_button = ttk.Button(delete_section, text="Delete Selected PKL", command=self.delete_selected_pkl)
        delete_button.pack(pady=10)
        
        # Delete Progress Label
        self.delete_progress_label = ttk.Label(delete_section, text="Ready to delete PKL file")
        self.delete_progress_label.pack(padx=10, pady=5)

        self.refresh_pkl_files_list()

    def create_mysql_page(self, frame):

        scrollable_frame = ScrollableFrame(frame)
        scrollable_frame.pack(fill="both", expand=True)

        # Login Frame
        self.login_frame = ttk.LabelFrame(scrollable_frame.scrollable_frame, text="Database Connection", padding=10)
        self.login_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(self.login_frame, text="Host:").grid(row=0, column=0, padx=5, pady=5)
        self.host_entry = ttk.Entry(self.login_frame)
        self.host_entry.insert(0, "localhost")
        self.host_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(self.login_frame, text="User:").grid(row=1, column=0, padx=5, pady=5)
        self.user_entry = ttk.Entry(self.login_frame)
        self.user_entry.insert(0, "root")
        self.user_entry.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(self.login_frame, text="Password:").grid(row=2, column=0, padx=5, pady=5)
        self.password_entry = ttk.Entry(self.login_frame, show="*")
        self.password_entry.grid(row=2, column=1, padx=5, pady=5)
        
        self.connect_btn = ttk.Button(self.login_frame, text="Connect", 
                                    command=self.connect_database)
        self.connect_btn.grid(row=3, column=0, columnspan=2, pady=10)
        
        # Modified Schema Selection Frame
        self.schema_selection_frame = ttk.LabelFrame(scrollable_frame.scrollable_frame, text="Schema Selection", padding=10)
        self.schema_selection_frame.pack(fill="x", padx=10, pady=5)
        self.schema_selection_frame.pack_forget()

        # Radio buttons for schema selection with modified command
        self.schema_choice = tk.StringVar(value="existing")
        self.existing_schema_radio = ttk.Radiobutton(
            self.schema_selection_frame,
            text="Use Existing Schema",
            variable=self.schema_choice,
            value="existing",
            command=self.on_schema_selection_change
        )
        self.existing_schema_radio.pack(pady=2)
        
        self.new_schema_radio = ttk.Radiobutton(
            self.schema_selection_frame,
            text="Create New Schema",
            variable=self.schema_choice,
            value="new",
            command=self.on_schema_selection_change
        )
        self.new_schema_radio.pack(pady=2)

        self.delete_schema_radio = ttk.Radiobutton(
            self.schema_selection_frame,
            text="Delete Schema",
            variable=self.schema_choice,
            value="delete",
            command=self.on_schema_selection_change
        )
        self.delete_schema_radio.pack(pady=2)
        
        # Existing Schema Selection Frame
        self.existing_schema_frame = ttk.Frame(self.schema_selection_frame)
        ttk.Label(self.existing_schema_frame, text="Select Schema:").pack(side=tk.LEFT, padx=5)
        self.mysql_schema_combobox = ttk.Combobox(self.existing_schema_frame, state="readonly")
        self.mysql_schema_combobox.pack(side=tk.LEFT, padx=5)
        self.refresh_schemas_btn = ttk.Button(
            self.existing_schema_frame, 
            text="↻", 
            width=3,
            command=self.refresh_schemas
        )
        self.refresh_schemas_btn.pack(side=tk.LEFT, padx=5)
        self.use_schema_btn = ttk.Button(
            self.existing_schema_frame,
            text="Use Selected Schema",
            command=self.use_existing_schema
        )
        self.use_schema_btn.pack(pady=5)

        # New Schema Creation Frame
        self.new_schema_frame = ttk.Frame(self.schema_selection_frame)
        ttk.Label(self.new_schema_frame, text="New Schema Name:").pack(pady=5)
        self.schema_name_entry = ttk.Entry(self.new_schema_frame)
        self.schema_name_entry.pack(pady=5)
        self.create_schema_btn = ttk.Button(
            self.new_schema_frame,
            text="Create Schema",
            command=self.create_schema
        )
        self.create_schema_btn.pack(pady=5)

        # Delete Schema/Table Frame
        self.delete_frame = ttk.Frame(self.schema_selection_frame)
        
        # Schema selection for deletion
        ttk.Label(self.delete_frame, text="Select Schema:").pack(pady=5)
        self.delete_schema_combobox = ttk.Combobox(self.delete_frame, state="readonly")
        self.delete_schema_combobox.pack(pady=5)
        self.delete_schema_combobox.bind('<<ComboboxSelected>>', self.on_schema_selected_for_delete)
        
        # Table selection for deletion
        ttk.Label(self.delete_frame, text="Select Table (optional):").pack(pady=5)
        self.delete_table_combobox = ttk.Combobox(self.delete_frame, state="readonly")
        self.delete_table_combobox.pack(pady=5)
        
        # Delete buttons
        self.delete_table_btn = ttk.Button(
            self.delete_frame,
            text="Delete Selected Table",
            command=self.delete_table,
            style="Danger.TButton"
        )
        self.delete_table_btn.pack(pady=5)
        
        self.delete_schema_btn = ttk.Button(
            self.delete_frame,
            text="Delete Selected Schema",
            command=self.delete_schema,
            style="Danger.TButton"
        )
        self.delete_schema_btn.pack(pady=5)

        # Create a custom style for danger buttons
        self.style = ttk.Style()
        self.style.configure("Danger.TButton", foreground="red")
        
        # Table Creation Frame (initially hidden)
        self.table_frame = ttk.LabelFrame(scrollable_frame.scrollable_frame, text="Create Table", padding=10)
        self.table_frame.pack(fill="x", padx=10, pady=5)
        self.table_frame.pack_forget()
        
        ttk.Label(self.table_frame, text="Table Name:").grid(row=0, column=0, padx=5, pady=5)
        self.table_name_entry = ttk.Entry(self.table_frame)
        self.table_name_entry.grid(row=0, column=1, padx=5, pady=5)

        self.use_example_var = tk.BooleanVar()
        self.use_example_checkbox = ttk.Checkbutton(
            self.table_frame, 
            text="Use Default Example", 
            variable=self.use_example_var,
            command=self.toggle_example
        )
        self.use_example_checkbox.grid(row=1, column=0, columnspan=2, pady=5)
        
        self.columns_text = tk.Text(self.table_frame, height=5, width=40)
        self.columns_text.grid(row=2, column=0, columnspan=2, padx=5, pady=5)
        ttk.Label(self.table_frame, 
                 text="Enter columns (one per line) in format: name type(size)").grid(
                     row=3, column=0, columnspan=2, padx=5)
        
        self.create_table_btn = ttk.Button(self.table_frame, text="Create Table", 
                                         command=self.create_table)
        self.create_table_btn.grid(row=4, column=0, columnspan=2, pady=10)
        
        # Data Import Frame (initially hidden)
        self.import_frame = ttk.LabelFrame(scrollable_frame.scrollable_frame, text="Import Data", padding=10)
        self.import_frame.pack(fill="x", padx=10, pady=5)
        self.import_frame.pack_forget()

        # Table selection for import
        self.table_choice = tk.StringVar(value="existing")
        self.existing_table_radio = ttk.Radiobutton(
            self.import_frame,
            text="Use Existing Table",
            variable=self.table_choice,
            value="existing",
            command=self.toggle_table_selection
        )
        self.existing_table_radio.pack(pady=2)
        
        self.new_table_radio = ttk.Radiobutton(
            self.import_frame,
            text="Create New Table",
            variable=self.table_choice,
            value="new",
            command=self.toggle_table_selection
        )
        self.new_table_radio.pack(pady=2)
        
        # Table selection combo
        self.table_selection_frame = ttk.Frame(self.import_frame)
        self.table_selection_frame.pack(pady=5)
        ttk.Label(self.table_selection_frame, text="Select Table:").pack(side=tk.LEFT, padx=5)
        self.mysql_table_combobox = ttk.Combobox(self.table_selection_frame, state="readonly")
        self.mysql_table_combobox.pack(side=tk.LEFT, padx=5)
        self.refresh_tables_btn = ttk.Button(
            self.table_selection_frame, 
            text="↻", 
            width=3,
            command=self.refresh_tables
        )
        self.refresh_tables_btn.pack(side=tk.LEFT, padx=5)
        
        # Import options
        self.chinese_var = tk.BooleanVar()
        self.chinese_checkbox = ttk.Checkbutton(
            self.import_frame, 
            text="CSV contains Chinese characters", 
            variable=self.chinese_var
        )
        self.chinese_checkbox.pack(pady=5)
        
        self.select_file_btn = ttk.Button(self.import_frame, text="Select CSV File", 
                                        command=self.select_csv_file)
        self.select_file_btn.pack(pady=5)
        
        self.file_label = ttk.Label(self.import_frame, text="No file selected")
        self.file_label.pack(pady=5)
        
        ttk.Label(self.import_frame, text="Field Separator:").pack(pady=2)
        self.separator_entry = ttk.Entry(self.import_frame)
        self.separator_entry.insert(0, ",")
        self.separator_entry.pack(pady=2)
        
        self.import_btn = ttk.Button(self.import_frame, text="Import Data", 
                                   command=self.import_data)
        self.import_btn.pack(pady=5)

    def create_mysql_settings(self, parent):
        fields = [("Host", "host"), ("Port", "port"), ("User", "user"), ("Password", "password")]
        
        for label, key in fields:
            ttk.Label(parent, text=label).pack(anchor="w", padx=10, pady=2)
            entry = ttk.Entry(parent,show="*" if key == "password" else None)
            if key != "password": 
                entry.insert(0, self.config["mysql"][key])
            entry.pack(fill="x", padx=10, pady=2)
            self.mysql_entries[key] = entry
        
        # Login Button
        self.login_button = ttk.Button(parent, text="Login", command=self.mysql_login)
        self.login_button.pack(pady=10)
        
        # Schema section with refresh button
        schema_frame = tk.Frame(parent)
        schema_frame.pack(fill="x", padx=10, pady=2)
        
        ttk.Label(schema_frame, text="Schema").pack(side=tk.LEFT, anchor="w", padx=(0,5))
        
        self.schema_combobox = ttk.Combobox(schema_frame, values=[], state="disabled", width=30)
        self.schema_combobox.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 10))
        self.schema_combobox.bind("<<ComboboxSelected>>", self.update_table_dropdown)
        
        # Refresh button for schemas
        refresh_schema_button = ttk.Button(schema_frame, text="↻", width=3, command=self.refresh_main_page_schemas)
        refresh_schema_button.pack(side=tk.RIGHT)
        
        # Table section with refresh button
        # table_frame = tk.Frame(parent)
        # table_frame.pack(fill="x", padx=10, pady=2)
        
        # ttk.Label(table_frame, text="Table").pack(side=tk.LEFT, anchor="w", padx=(0,5))
        
        # self.table_combobox = ttk.Combobox(table_frame, state="disabled", width=30)
        # self.table_combobox.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 10))
        
        # # Refresh button for tables
        # refresh_table_button = ttk.Button(table_frame, text="↻", width=3, command=self.refresh_main_page_tables)
        # refresh_table_button.pack(side=tk.RIGHT)

    def mysql_login(self):
        try:
            # Attempt to connect to MySQL
            self.mysql_connection = mysql.connector.connect(
                user=self.mysql_entries["user"].get(),
                password=self.mysql_entries["password"].get(),
                host=self.mysql_entries["host"].get(),
                port=self.mysql_entries["port"].get()
            )
            
            # If connection successful
            schemas = self.get_mysql_schemas()
            
            # Enable schema dropdown and populate with schemas
            self.schema_combobox['state'] = 'readonly'
            self.schema_combobox['values'] = schemas
            
            # Reset table dropdown
            # self.table_combobox['state'] = 'disabled'
            # self.table_combobox['values'] = []
            
            # Show success message
            messagebox.showinfo("Success", "MySQL Login Successful!")
            
        except Exception as e:
            # Disable schema and table dropdowns
            self.schema_combobox['state'] = 'disabled'
            self.schema_combobox['values'] = []
            # self.table_combobox['state'] = 'disabled'
            # self.table_combobox['values'] = []
            
            # Show error message
            messagebox.showerror("Login Error", f"Failed to connect: {str(e)}")
            self.mysql_connection = None


    def create_llm_settings(self, parent):
        ttk.Label(parent, text="LLM Model").pack(anchor="w", padx=10, pady=2)
        self.model_name = ttk.Combobox(parent, values=self.get_ollama_models(), state="readonly")
        self.model_name.set(self.config["llm_models"]["default"])
        self.model_name.pack(fill="x", padx=10, pady=2)
        
        ttk.Label(parent, text="Temperature").pack(anchor="w", padx=10, pady=2)
        self.temperature = ttk.Entry(parent)
        self.temperature.insert(0, str(self.config["llm_models"]["temperature"]))
        self.temperature.pack(fill="x", padx=10, pady=2)
        
        ttk.Label(parent, text="Top K Value").pack(anchor="w", padx=10, pady=2)
        self.k_value = ttk.Entry(parent)
        self.k_value.insert(0, str(self.config["llm_models"]["k_value"]))
        self.k_value.pack(fill="x", padx=10, pady=2)

    def create_file_settings(self, parent):
        # Create notebook for different topics
        topic_notebook = ttk.Notebook(parent)
        topic_notebook.pack(fill="both", expand=True)
        
        # Create frames for each topic
        topics = {
            "Science": {
                "table": self.config["mysql_database"]["Science_table"],
                "pkl": self.config["processed_pkl_file"]["Science_pkl_file"],
                "docs": self.config["file_name"]["Science_file_read"]
            },
            "Apologetic": {
                "table": self.config["mysql_database"]["Apologetic_table"],
                "pkl": self.config["processed_pkl_file"]["Apologetic_pkl_file"],
                "docs": self.config["file_name"]["Apologetic_file_read"]
            },
            "Ethic": {
                "table": self.config["mysql_database"]["Ethic_table"],
                "pkl": self.config["processed_pkl_file"]["Ethic_pkl_file"],
                "docs": self.config["file_name"]["Ethic_file_read"]
            },
            "Marriage":{
                "table": self.config["mysql_database"]["Marriage_table"],
                "pkl": self.config["processed_pkl_file"]["Marriage_pkl_file"],
                "docs": self.config["file_name"]["Marriage_file_read"]
            }   
        }
        
        self.topic_entries = {}

        for topic, paths in topics.items():
            frame = ttk.Frame(topic_notebook)
            topic_notebook.add(frame, text=topic)

            # Schema Dropdown Section
            schema_frame = ttk.LabelFrame(frame, text="Select Schema")
            schema_frame.pack(fill="x", padx=10, pady=5)
            
            schema_var = tk.StringVar()
            schema_dropdown = ttk.Combobox(schema_frame, textvariable=schema_var, state="readonly")
            
            # Populate the schema dropdown with available schemas
            schemas = self.get_mysql_schemas()
            schema_dropdown['values'] = schemas
            schema_dropdown.pack(fill="x", padx=10, pady=5)
            schema_dropdown.set(self.config["mysql_database"]["schema"])  # Set default schema from config
            
            # Refresh button for schemas
            refresh_schema_button = ttk.Button(
                schema_frame, 
                text="↻", 
                width=3,
                command=lambda t=topic, d=schema_dropdown: self.refresh_schemas_for_topic(t, d)
            )
            refresh_schema_button.pack(side="right", padx=5)

            # Table Dropdown Section
            table_frame = ttk.LabelFrame(frame, text="Select Table")
            table_frame.pack(fill="x", padx=10, pady=5)
            
            table_var = tk.StringVar()
            table_dropdown = ttk.Combobox(table_frame, textvariable=table_var, state="readonly")
            
            # Populate the table dropdown with tables from the selected schema
            schema = schema_dropdown.get()
            tables = self.get_mysql_tables(schema) if schema else []
            table_dropdown['values'] = tables
            table_dropdown.pack(fill="x", padx=10, pady=5)
            table_dropdown.set(paths["table"])  # Set default value from config
            
            # Refresh button for tables
            refresh_table_button = ttk.Button(
                table_frame, 
                text="↻", 
                width=3,
                command=lambda t=topic, s=schema_dropdown, d=table_dropdown: self.refresh_tables_for_topic(t, s, d)
            )
            refresh_table_button.pack(side="right", padx=5)
            
            # PKL File Section
            pkl_frame = ttk.LabelFrame(frame, text="PKL File")
            pkl_frame.pack(fill="x", padx=10, pady=5)
            
            pkl_entry = ttk.Entry(pkl_frame)
            pkl_entry.insert(0, paths["pkl"])
            pkl_entry.pack(side="left", fill="x", expand=True, padx=5)
            
            pkl_button = ttk.Button(
                pkl_frame, 
                text="Browse",
                command=lambda t=topic, e=pkl_entry: self.browse_pkl_file(t, e)
            )
            pkl_button.pack(side="right")

            # Document Folder Section 
            doc_frame = ttk.LabelFrame(frame, text="Document Folder")
            doc_frame.pack(fill="x", padx=10, pady=5)
            
            doc_entry = ttk.Entry(doc_frame)
            doc_entry.insert(0, paths["docs"])
            doc_entry.pack(side="left", fill="x", expand=True, padx=5)
            
            doc_button = ttk.Button(
                doc_frame,
                text="Browse",
                command=lambda t=topic, e=doc_entry: self.browse_doc_folder(t, e)
            )
            doc_button.pack(side="right")

            # Store the entries for each topic
            self.topic_entries[topic] = {
                "schema": schema_var,
                "pkl": pkl_entry,
                "docs": doc_entry,
                "table": table_var
            }

    def refresh_schemas_for_topic(self, topic, schema_dropdown):
        """Refresh the schema dropdown for a specific topic."""
        schemas = self.get_mysql_schemas()
        if schemas:
            schema_dropdown['values'] = schemas
            schema_dropdown.set(schemas[0])  # Set the first schema as default
        else:
            schema_dropdown['values'] = []
            schema_dropdown.set('')
            messagebox.showwarning("Warning", "No schemas found.")

    def refresh_tables_for_topic(self, topic, schema_dropdown, table_dropdown):
        """Refresh the table dropdown for a specific topic based on the selected schema."""
        schema = schema_dropdown.get()
        if not schema:
            messagebox.showwarning("Warning", "Please select a schema first.")
            return
        
        tables = self.get_mysql_tables(schema)
        if tables:
            table_dropdown['values'] = tables
            table_dropdown.set(tables[0])  # Set the first table as default
        else:
            table_dropdown['values'] = []
            table_dropdown.set('')
            messagebox.showwarning("Warning", f"No tables found in schema: {schema}")
    # def create_file_settings(self, parent):
    #     # PKL File Section
    #     pkl_file_frame = tk.Frame(parent)
    #     pkl_file_frame.pack(fill="x", padx=10, pady=2)

    #     ttk.Label(pkl_file_frame, text="PKL File").pack(side=tk.LEFT, anchor="w", padx=(0,5))
        
    #     self.pkl_file = ttk.Combobox(pkl_file_frame, values=self.get_pkl_files(), state="readonly", width=30)
    
    #     # Get the directory of the current script (app.py)
    #     current_dir = os.path.dirname(os.path.abspath(__file__))

    #     # Navigate up one level to the General_AI_Application directory
    #     base_dir = os.path.dirname(current_dir)

    #     # Build the path to the PKL_File folder relative to the base directory
    #     pkl_folder = os.path.join(base_dir, "PKL_File")

    #     path_modified = self.config["processed_pkl_file"]["pkl_file"].replace(pkl_folder, "").lstrip("\\")

    #     self.pkl_file.set(path_modified)
    #     self.pkl_file.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 10))

    #     refresh_pkl_button = ttk.Button(pkl_file_frame, text="↻", width=3, command=self.refresh_pkl_files)
    #     refresh_pkl_button.pack(side=tk.RIGHT)
        
    #     # Document Folder Section
    #     doc_folder_frame = tk.Frame(parent)
    #     doc_folder_frame.pack(fill="x", padx=10, pady=2)
        
    #     self.file_read = ttk.Entry(doc_folder_frame, width=40)
    #     self.file_read.insert(0, self.config["file_name"]["file_read"])
    #     self.file_read.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 10))
        
    #     browse_button = ttk.Button(doc_folder_frame, text="Browse", command=self.browse_pkl_file_folder)
    #     browse_button.pack(side=tk.RIGHT)

    def refresh_pkl_files(self):
        """Refresh the list of PKL files in the dropdown"""
        pkl_files = self.get_pkl_files()
        self.pkl_file['values'] = pkl_files
        if pkl_files:
            self.pkl_file.set(pkl_files[0])


    def browse_pkl_file(self, topic, entry):
        filename = filedialog.askopenfilename(
            title=f"Select PKL File for {topic}",
            filetypes=[("PKL files", "*.pkl")]
        )
        if filename:
            entry.delete(0, tk.END)
            entry.insert(0, filename)

    def browse_doc_folder(self, topic, entry):
        folder = filedialog.askdirectory(
            title=f"Select Document Folder for {topic}"
        )
        if folder:
            entry.delete(0, tk.END)
            entry.insert(0, folder)

    # def browse_pkl_file_folder(self):
    #     # Get the initial directory (use the current config value or default to home directory)
    #     initial_dir = self.file_read.get() if os.path.exists(self.file_read.get()) else os.path.expanduser("~")
        
    #     # Open folder selection dialog
    #     selected_folder = filedialog.askdirectory(
    #         title="Select Document Folder", 
    #         initialdir=initial_dir
    #     )
        
    #     # Update the entry if a folder was selected
    #     if selected_folder:
    #         self.file_read.delete(0, tk.END)
    #         self.file_read.insert(0, selected_folder)

    def browse_document_folder(self):
        folder_selected = filedialog.askdirectory()
        if folder_selected:
            self.document_folder_path.set(folder_selected)

    def create_pkl_file(self):
        pkl_name = self.pkl_file_name_entry.get()
        folder_path = self.document_folder_path.get()
        if not pkl_name or not folder_path:
            tk.messagebox.showwarning("Input Error", "Please provide both the PKL file name and document folder.")
            return
        
        self.progress_label.config(text="Creating PKL file.")
        self.animation_active = True  # Flag to control animation
        self.animate_dots()  # Start the animation

        # Add logic to create PKL file in a separate thread
        def task():
            self.create_button['state']='disabled'
            process_folder_to_pkl(pkl_name, folder_path)  # Your existing PKL creation logic
            self.animation_active = False  # Stop animation
            self.progress_label.config(text="PKL file creation complete!")
            tk.messagebox.showinfo("Success", f"PKL file '{pkl_name}.pkl' has been created.")
            self.create_button['state']='normal'

        # Run the task in a separate thread to keep the UI responsive
        from threading import Thread
        Thread(target=task).start()

    def animate_dots(self):
        if self.animation_active:
            current_text = self.progress_label["text"]
            if current_text.endswith("..."):
                self.progress_label.config(text="Creating PKL file")
            else:
                self.progress_label.config(text=current_text + ".")
            self.progress_label.after(500, self.animate_dots)  # Update every

    def refresh_pkl_files_list(self):

        try:
            # Ensure document folder is selected
            if not self.delete_folder_path.get():
                messagebox.showwarning("Warning", "Please select a document folder first.")
                return
            
            # Get all .pkl files in the selected folder
            pkl_files = [f for f in os.listdir(self.delete_folder_path.get()) if f.endswith('.pkl')]
            
            # Update dropdown
            self.pkl_files_dropdown['values'] = pkl_files
            
            # Clear previous selection
            self.pkl_files_var.set('')
            
            # Update progress label
            if pkl_files:
                self.delete_progress_label.config(text=f"Found {len(pkl_files)} PKL files")
            else:
                self.delete_progress_label.config(text="No PKL files found")
        
        except Exception as e:
            messagebox.showerror("Error", f"Error refreshing PKL files: {str(e)}")

    def delete_selected_pkl(self):
        """
        Delete the selected PKL file
        """
        try:
            # Get selected file
            selected_file = self.pkl_files_var.get()
            
            if not selected_file:
                messagebox.showwarning("Warning", "Please select a PKL file to delete.")
                return
            
            # Confirm deletion
            confirm = messagebox.askyesno("Confirm Deletion", 
                                        f"Are you sure you want to delete {selected_file}?")
            
            if confirm:
                # Construct full file path
                full_path = os.path.join(self.delete_folder_path.get(), selected_file)
                
                # Delete file
                os.remove(full_path)
                
                # Refresh list
                self.refresh_pkl_files_list()
                
                # Update progress label
                self.delete_progress_label.config(text=f"Deleted {selected_file} successfully")
                
                # Clear selection
                self.pkl_files_var.set('')
        
        except FileNotFoundError:
            messagebox.showerror("Error", f"File {selected_file} not found.")
        except PermissionError:
            messagebox.showerror("Error", f"Permission denied to delete {selected_file}.")
        except Exception as e:
            messagebox.showerror("Error", f"Error deleting PKL file: {str(e)}")
 
    def get_ollama_models(self) -> List[str]:
        """Fetch available Ollama models from the local Ollama API"""
        try:
            response = requests.get('http://localhost:11434/api/tags')
            if response.status_code == 200:
                models = [model['name'] for model in response.json()['models']]
                return models if models else ["No models found"]
            return ["Error fetching models"]
        except Exception as e:
            print(f"Error fetching Ollama models: {e}")
            return ["Error connecting to Ollama"]

    def get_mysql_schemas(self) -> List[str]:
        """Get available MySQL schemas"""
        try:
            if not self.mysql_connection:
                self.connect_to_mysql()
            
            if self.mysql_connection:
                cursor = self.mysql_connection.cursor()
                cursor.execute("SHOW DATABASES")
                schemas = [x[0] for x in cursor.fetchall()]
                cursor.close()
                return schemas
            return []
        except Exception as e:
            print(f"Error fetching schemas: {e}")
            return []

    def get_mysql_tables(self, schema: str) -> List[str]:
        """Get available tables for the selected schema"""
        try:
            if not self.mysql_connection:
                self.connect_to_mysql()
            
            if self.mysql_connection:
                cursor = self.mysql_connection.cursor()
                cursor.execute(f"USE {schema}")
                cursor.execute("SHOW TABLES")
                tables = [x[0] for x in cursor.fetchall()]
                cursor.close()
                return tables
            return []
        except Exception as e:
            print(f"Error fetching tables: {e}")
            return []

    def get_pkl_files(self) -> List[str]:
        """Get available PKL files in the 'PKL_File' directory"""
        # Determine the directory of the current script
        current_dir = os.path.dirname(os.path.abspath(__file__))
        main_folder=os.path.dirname(current_dir)
        pkl_folder = os.path.join(main_folder, 'PKL_File')
        
        # Ensure the PKL_File directory exists
        os.makedirs(pkl_folder, exist_ok=True)
        
        # Get all .pkl files in the PKL_File directory
        pkl_files = glob.glob(os.path.join(pkl_folder, "*.pkl"))

        # Return just the filenames, not full paths
        return [os.path.basename(f) for f in pkl_files]

    def connect_to_mysql(self):
        """Establish MySQL connection"""
        try:
            self.mysql_connection = mysql.connector.connect(
                user=self.mysql_entries["user"].get(),
                password=self.mysql_entries["password"].get(),
                host=self.mysql_entries["host"].get(),
                port=self.mysql_entries["port"].get()
            )
        except Exception as e:
            #print(f"Error connecting to MySQL: {e}")
            self.mysql_connection = None

    def refresh_main_page_schemas(self):
        """Refresh the list of MySQL schemas"""
        try:
            if not self.mysql_connection:
                self.mysql_login()  # This will attempt to establish a connection
            
            if self.mysql_connection:
                schemas = self.get_mysql_schemas()
                
                # Enable schema dropdown and populate with schemas
                self.schema_combobox['state'] = 'readonly'
                self.schema_combobox['values'] = schemas
                
                if schemas:
                    self.schema_combobox.set(schemas[0])  # Set first schema
                
                # Reset table dropdown
                self.table_combobox['state'] = 'disabled'
                self.table_combobox['values'] = []
                
                messagebox.showinfo("Refresh", "Schemas refreshed successfully!")
            else:
                messagebox.showerror("Error", "No MySQL connection. Please login first.")
        
        except Exception as e:
            messagebox.showerror("Refresh Error", f"Failed to refresh schemas: {str(e)}")

    def refresh_main_page_tables(self):

        try:
            schema = self.schema_combobox.get()
            
            if not schema:
                messagebox.showwarning("Warning", "Please select a schema first.")
                return
            
            if not self.mysql_connection:
                self.mysql_login()  # This will attempt to establish a connection
            
            if self.mysql_connection:
                tables = self.get_mysql_tables(schema)
                
                if tables:
                    # Enable the table dropdown
                    self.table_combobox['state'] = 'readonly'
                    self.table_combobox['values'] = tables
                    self.table_combobox.set(tables[0])
                    
                    messagebox.showinfo("Refresh", "Tables refreshed successfully!")
                else:
                    # Disable the table dropdown if no tables found
                    self.table_combobox['state'] = 'disabled'
                    self.table_combobox['values'] = []
                    messagebox.showwarning("Warning", f"No tables found in schema: {schema}")
            else:
                messagebox.showerror("Error", "No MySQL connection. Please login first.")
        
        except Exception as e:
            messagebox.showerror("Refresh Error", f"Failed to refresh tables: {str(e)}")

    def update_table_dropdown(self, *args):
        """Update table dropdown when schema selection changes"""
        schema = self.schema_combobox.get()
        
        # if schema:
        #     tables = self.get_mysql_tables(schema)
        #     if tables:
        #         # Enable the table dropdown
        #         self.table_combobox['state'] = 'readonly'
        #         self.table_combobox['values'] = tables
        #         # Automatically select the first table
        #         self.table_combobox.set(tables[0])
        #     else:
        #         # Disable the table dropdown if no tables found
        #         self.table_combobox['state'] = 'disabled'
        #         self.table_combobox['values'] = []

    def update_config(self) -> Dict[str, Any]:
        self.config["llm_models"]["default"] = self.model_name.get()
        self.config["llm_models"]["temperature"] = float(self.temperature.get())
        self.config["llm_models"]["k_value"] = int(self.k_value.get())
        
        self.config["mysql"]["user"] = self.mysql_entries["user"].get()
        self.config["mysql"]["host"] = self.mysql_entries["host"].get()
        self.config["mysql"]["port"] = self.mysql_entries["port"].get()
        self.config["mysql"]["password"] = self.mysql_entries["password"].get()
        
        self.config["mysql_database"]["schema"] = self.schema_combobox.get()

        for topic, entries in self.topic_entries.items():
            self.config["mysql_database"][f"{topic}_table"] = entries["table"].get()
            self.config["processed_pkl_file"][f"{topic}_pkl_file"] = entries["pkl"].get()
            self.config["file_name"][f"{topic}_file_read"] = entries["docs"].get()


        # for topic, entries in self.topic_entries.items():
        #     if topic == "Science":
        #         self.config["mysql_database"]["Science_table"] = entries["table"]
        #         self.config["processed_pkl_file"]["Science_pkl_file"] = entries["pkl"].get()
        #         self.config["file_name"]["Science_file_read"] = entries["docs"].get()
        #     elif topic == "Apologethic":
        #         self.config["mysql_database"]["Apologethic_table"] = entries["table"]
        #         self.config["processed_pkl_file"]["Apologethic_pkl_file"] = entries["pkl"].get()
        #         self.config["file_name"]["Apologethic_file_read"] = entries["docs"].get()
        #     elif topic == "Ethic":
        #         self.config["mysql_database"]["Ethic_table"] = entries["table"]
        #         self.config["processed_pkl_file"]["Ethic_pkl_file"] = entries["pkl"].get()
        #         self.config["file_name"]["Ethic_file_read"] = entries["docs"].get()
        
        
        return self.config

    def test_connection(self):
        try:
            self.connect_to_mysql()
            if self.mysql_connection:
                messagebox.showinfo("Success", "MySQL connection successful!")
                self.mysql_connection.close()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to connect to MySQL: {str(e)}")

    def start_application(self):
        try:
            updated_config = self.update_config()
            
            # Test connection one final time
            self.connect_to_mysql()
            if self.mysql_connection:
                self.mysql_connection.close()
            
            # Save the configuration
            ConfigManager.save_config(updated_config)
            
            # Hide the configuration window
            self.root.withdraw()
        
            current_dir = os.path.dirname(os.path.abspath(__file__))
    
            app_folder = 'application'

            # Start the streamlit application
            # Original
            #subprocess.Popen(["flask", "--app", app_folder, "run"])

            # Modified (To solve the issue of not being open the application without python m)
            subprocess.Popen(["python","-m","flask", "--app", app_folder, "run"])

        except Exception as e:
            messagebox.showerror("Error", f"Failed to start application: {str(e)}")

    def quit_application(self):
        if messagebox.askyesno("Exit", "Are you sure you want to exit?"):
            if self.connection:
                self.connection.close()
            self.root.quit()

    def open_user_manual(self):
        webbrowser.open("https://docs.google.com/document/d/1vy_CdL67WuOThyHBO9eI7Og6kzMmauV6mn3jIMuB0MY/edit?usp=sharing")

    def show_about(self):
        about_text = """General AI Application v1.0
        
A user-friendly interface for setup the configuration of the app.

Features:
• Quickly set up and start an AI application
• Configure LLM model settings
• Generate a PKL file for a document by embedding it into chunks
• Test the connection to MySQL Workbench
• Easily connect to MySQL and select a database
• Create schemas and tables without opening MySQL Workbench"""
        
        messagebox.showinfo("About MySQL Database Helper", about_text)

    def connect_as_admin(self):
        try:
            # Modified to include local_infile flag
            self.admin_connection = mysql.connector.connect(
                host=self.admin_host_entry.get(),
                user="root",
                password=self.admin_password_entry.get(),
                allow_local_infile=True,
                init_command="SET GLOBAL local_infile=1"
            )
            messagebox.showinfo("Success", "Connected as root successfully!")
            self.schema_ops_frame.grid()
            self.refresh_schemas()
            
        except mysql.connector.Error as err:
            messagebox.showerror("Error", f"Failed to connect as root:\n{err}")
    
    def refresh_schemas(self):
        if not self.connection:
            return
            
        try:
            cursor = self.connection.cursor()
            cursor.execute("SHOW DATABASES")
            databases = cursor.fetchall()
            schema_names = [db[0] for db in databases if db[0] not in 
                          ['information_schema', 'mysql', 'performance_schema', 'sys']]
            self.mysql_schema_combobox['values'] = schema_names
            if schema_names:
                self.mysql_schema_combobox.set(schema_names[0])
        except mysql.connector.Error as err:
            messagebox.showerror("Error", f"Failed to fetch schemas:\n{err}")

    def use_existing_schema(self):
        selected_schema = self.mysql_schema_combobox.get()
        if not selected_schema:
            messagebox.showerror("Error", "Please select a schema!")
            return
            
        try:
            self.connection.database = selected_schema
            self.current_schema = selected_schema
            messagebox.showinfo("Success", f"Connected to schema {selected_schema}")
            self.show_main_ui()
        except mysql.connector.Error as err:
            messagebox.showerror("Error", f"Failed to use schema:\n{err}")
    
    def create_schema(self):
        schema_name = self.schema_name_entry.get()
        if not schema_name:
            messagebox.showerror("Error", "Please enter a schema name!")
            return
            
        try:
            cursor = self.connection.cursor()
            cursor.execute(f"CREATE DATABASE {schema_name} DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            self.connection.commit()
            self.connection.database = schema_name
            self.current_schema = schema_name
            messagebox.showinfo("Success", f"Schema {schema_name} created successfully!")
            self.show_main_ui()
            
        except mysql.connector.Error as err:
            messagebox.showerror("Error", f"Failed to create schema:\n{err}")
    
    def delete_schema(self):
        if not self.admin_connection:
            messagebox.showerror("Error", "Please connect as root first!")
            return
            
        selection = self.schema_listbox.curselection()
        if not selection:
            messagebox.showerror("Error", "Please select a schema to delete!")
            return
            
        schema_name = self.schema_listbox.get(selection[0])
        if messagebox.askyesno("Confirm Delete", 
                             f"Are you sure you want to delete the schema '{schema_name}'?\n"
                             "This action cannot be undone!"):
            try:
                cursor = self.admin_connection.cursor()
                cursor.execute(f"DROP DATABASE {schema_name}")
                self.admin_connection.commit()
                messagebox.showinfo("Success", f"Schema {schema_name} deleted successfully!")
                self.refresh_schemas()
                
            except mysql.connector.Error as err:
                messagebox.showerror("Error", f"Failed to delete schema:\n{err}")
        
    def connect_database(self):
        try:
            self.connection = mysql.connector.connect(
                host=self.host_entry.get(),
                user=self.user_entry.get(),
                password=self.password_entry.get(),
                allow_local_infile=True,
                init_command="SET GLOBAL local_infile=1"
            )
            messagebox.showinfo("Success", "Connected successfully!")
            self.schema_selection_frame.pack(after=self.login_frame)
            self.refresh_schemas()
            # Trigger the initial schema selection UI
            self.on_schema_selection_change()
            
        except mysql.connector.Error as err:
            messagebox.showerror("Error", f"Failed to connect:\n{err}")

    def on_schema_selection_change(self, *args):
        """New method to handle schema selection changes"""
        # Hide all frames first
        self.existing_schema_frame.pack_forget()
        self.new_schema_frame.pack_forget()
        self.delete_frame.pack_forget()
        
        # Hide table and import frames temporarily
        self.table_frame.pack_forget()
        self.import_frame.pack_forget()
        
        choice = self.schema_choice.get()
        if choice == "existing":
            self.existing_schema_frame.pack(pady=5)
            self.refresh_schemas()
        elif choice == "new":
            self.new_schema_frame.pack(pady=5)
        elif choice == "delete":
            self.delete_frame.pack(pady=5)
            self.refresh_schemas_for_delete()
    
    def toggle_schema_selection(self):
        # Hide all frames first
        self.existing_schema_frame.pack_forget()
        self.new_schema_frame.pack_forget()
        self.delete_frame.pack_forget()
        
        choice = self.schema_choice.get()
        if choice == "existing":
            self.existing_schema_frame.pack(pady=5)
            self.refresh_schemas()
        elif choice == "new":
            self.new_schema_frame.pack(pady=5)
        elif choice == "delete":
            self.delete_frame.pack(pady=5)
            self.refresh_schemas_for_delete()

    def refresh_schemas_for_delete(self):
        """Refresh schemas list in the delete frame"""
        if not self.connection:
            return
            
        try:
            cursor = self.connection.cursor()
            cursor.execute("SHOW DATABASES")
            databases = cursor.fetchall()
            schema_names = [db[0] for db in databases if db[0] not in 
                          ['information_schema', 'mysql', 'performance_schema', 'sys']]
            self.delete_schema_combobox['values'] = schema_names
            if schema_names:
                self.delete_schema_combobox.set(schema_names[0])
                self.on_schema_selected_for_delete(None)
        except mysql.connector.Error as err:
            messagebox.showerror("Error", f"Failed to fetch schemas:\n{err}")

    def on_schema_selected_for_delete(self, event):
        """Update table list when a schema is selected in delete frame"""
        selected_schema = self.delete_schema_combobox.get()
        if not selected_schema:
            return
            
        try:
            cursor = self.connection.cursor()
            cursor.execute(f"USE {selected_schema}")
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            table_names = [table[0] for table in tables]
            self.delete_table_combobox['values'] = table_names
            if table_names:
                self.delete_table_combobox.set(table_names[0])
            else:
                self.delete_table_combobox.set('')
        except mysql.connector.Error as err:
            messagebox.showerror("Error", f"Failed to fetch tables:\n{err}")

    def delete_table(self):
        """Delete the selected table after confirmation"""
        selected_schema = self.delete_schema_combobox.get()
        selected_table = self.delete_table_combobox.get()
        
        if not selected_schema:
            messagebox.showerror("Error", "Please select a schema first!")
            return
            
        if not selected_table:
            messagebox.showerror("Error", "Please select a table to delete!")
            return
            
        # Double confirmation for table deletion
        if not messagebox.askyesno("Warning", 
                                 f"Are you sure you want to delete the table '{selected_table}' from schema '{selected_schema}'?\n"
                                 "This will delete ALL data within this table!"):
            return
            
        try:
            cursor = self.connection.cursor()
            cursor.execute(f"USE {selected_schema}")
            cursor.execute(f"DROP TABLE {selected_table}")
            self.connection.commit()
            
            messagebox.showinfo("Success", f"Table '{selected_table}' has been deleted!")
            self.on_schema_selected_for_delete(None)  # Refresh table list
            
        except mysql.connector.Error as err:
            messagebox.showerror("Error", f"Failed to delete table:\n{err}")

    def delete_schema(self):
        """Delete the selected schema after confirmation"""
        selected_schema = self.delete_schema_combobox.get()
        
        if not selected_schema:
            messagebox.showerror("Error", "Please select a schema to delete!")
            return
            
        # Prevent deletion of system schemas
        system_schemas = ['information_schema', 'mysql', 'performance_schema', 'sys']
        if selected_schema in system_schemas:
            messagebox.showerror("Error", "Cannot delete system schemas!")
            return
            
        # Double confirmation for schema deletion
        if not messagebox.askyesno("Warning", 
                                 f"Are you sure you want to delete the schema '{selected_schema}'?\n"
                                 "This will delete ALL tables and data within this schema!"):
            return
            
        try:
            cursor = self.connection.cursor()
            cursor.execute(f"DROP DATABASE {selected_schema}")
            self.connection.commit()
            
            messagebox.showinfo("Success", f"Schema '{selected_schema}' has been deleted!")
            self.refresh_schemas_for_delete()  # Refresh schema list
            
        except mysql.connector.Error as err:
            messagebox.showerror("Error", f"Failed to delete schema:\n{err}")

    def toggle_table_selection(self):
        """Modified method to maintain frame order"""
        if self.table_choice.get() == "existing":
            self.table_frame.pack_forget()
            self.table_selection_frame.pack(pady=5)
            self.refresh_tables()
        else:
            # Ensure table frame is packed in the correct position
            self.table_frame.pack(after=self.schema_selection_frame)
            self.table_selection_frame.pack_forget()
            # Make sure import frame stays below
            self.import_frame.pack_forget()
            self.import_frame.pack(after=self.table_frame)

    def refresh_tables(self):
        if not self.connection:
            return
            
        try:
            cursor = self.connection.cursor()
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            table_names = [table[0] for table in tables]
            self.mysql_table_combobox['values'] = table_names
            if table_names:
                self.mysql_table_combobox.set(table_names[0])
        except mysql.connector.Error as err:
            messagebox.showerror("Error", f"Failed to fetch tables:\n{err}")

    def show_main_ui(self):
        """Modified method to ensure correct frame ordering"""
        # Unpack all frames first
        self.table_frame.pack_forget()
        self.import_frame.pack_forget()
        
        # Pack frames in correct order
        self.table_frame.pack(after=self.schema_selection_frame)
        self.import_frame.pack(after=self.table_frame)
        self.refresh_tables()

    # Add new method to handle the checkbox toggle
    def toggle_example(self):
        if self.use_example_var.get():
            default_columns = """ID VARCHAR (50)
File_Name  VARCHAR (50)
Radio_Show_Name VARCHAR (50)
Chinese_Summary VARCHAR (500)
English_Summary VARCHAR (5000)
Chinese_Keyword VARCHAR (500)
English_Keyword VARCHAR (5000)
Radio_Link VARCHAR (5000)"""
            self.columns_text.delete('1.0', tk.END)
            self.columns_text.insert('1.0', default_columns)
        else:
            self.columns_text.delete('1.0', tk.END)
            
    def create_table(self):
        if not self.connection:
            messagebox.showerror("Error", "Please connect to database first!")
            return
            
        table_name = self.table_name_entry.get()
        if not table_name:
            messagebox.showerror("Error", "Please enter a table name!")
            return
            
        columns = self.columns_text.get("1.0", tk.END).strip().split('\n')
        if not columns:
            messagebox.showerror("Error", "Please enter column definitions!")
            return
            
        try:
            cursor = self.connection.cursor()
            
            # Add DEFAULT CHARACTER SET utf8mb4 for Chinese support
            create_query = f"CREATE TABLE {table_name} ("
            create_query += ", ".join(columns)
            create_query += ") DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            
            cursor.execute(create_query)
            self.connection.commit()
            self.current_table = table_name
            messagebox.showinfo("Success", f"Table {table_name} created successfully!")
            
        except mysql.connector.Error as err:
            messagebox.showerror("Error", f"Failed to create table:\n{err}")
            
    def select_csv_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")])
        if file_path:
            self.file_label.config(text=file_path)
            
    def import_data(self):
        if not self.connection or not self.current_table:
            messagebox.showerror("Error", "Please connect to database and create a table first!")
            return
        
        # Get the current table based on selection method
        if self.table_choice.get() == "existing":
            self.current_table = self.mysql_table_combobox.get()
        else:
            if not self.current_table:
                messagebox.showerror("Error", "Please create a table first!")
                return
        
        file_path = self.file_label.cget("text")
        if file_path == "No file selected":
            messagebox.showerror("Error", "Please select a CSV file!")
            return
            
        try:
            cursor = self.connection.cursor()
            
            # Get column names from the database table
            cursor.execute(f"SHOW COLUMNS FROM {self.current_table}")
            db_columns = [column[0] for column in cursor.fetchall()]

            # Construct LOAD DATA INFILE command
            load_data_query = f"""
            LOAD DATA LOCAL INFILE '{file_path.replace('\\', '\\\\')}'
            INTO TABLE {self.current_table}
            CHARACTER SET {'utf8mb4' if self.chinese_var.get() else 'utf8'}
            FIELDS TERMINATED BY '{self.separator_entry.get()}'
            ENCLOSED BY '"'
            LINES TERMINATED BY '\\r\\n'
            IGNORE 1 LINES
            ({', '.join(db_columns)})
            """
             
            cursor.execute(load_data_query)
            self.connection.commit()
            
            messagebox.showinfo("Success", "Data imported successfully!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to import data:\n{str(e)}")

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = ConfigApp()
    app.run()