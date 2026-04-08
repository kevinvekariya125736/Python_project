import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import csv
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

class LibraryManagementSystem:
    def __init__(self, root):
        self.root = root
        self.root.title("Modern Library Management System")
        self.root.geometry("1400x800") 
        
        # Maximize window automatically
        try:
            self.root.state('zoomed') 
        except tk.TclError:
            self.root.attributes('-zoomed', True) 
            
        self.root.config(bg="#f4f6f9")

        # Variables
        self.title_var = tk.StringVar()
        self.author_var = tk.StringVar()
        self.year_var = tk.StringVar()
        self.isbn_var = tk.StringVar()
        self.student_var = tk.StringVar()

        self.setup_database()
        self.setup_styles()
        self.create_layout()
        
        self.switch_page("Dashboard")

    def setup_database(self):
        self.conn = sqlite3.connect("library_real.db")
        self.cur = self.conn.cursor()
        self.cur.execute("""CREATE TABLE IF NOT EXISTS books 
                            (id INTEGER PRIMARY KEY, title TEXT, author TEXT, 
                             year TEXT, isbn TEXT, status TEXT, issued_to TEXT)""")
        self.conn.commit()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        
        style.configure("Treeview.Heading", background="#0A192F", foreground="white", font=("Arial", 11, "bold"), padding=10)
        style.map("Treeview.Heading", background=[('active', '#112240')])
        
        style.configure("Treeview", font=("Arial", 11), rowheight=35, background="white", fieldbackground="white", borderwidth=0)
        style.map("Treeview", background=[('selected', '#e8f0fe')], foreground=[('selected', 'black')])

    def create_layout(self):
        # ==================== SIDEBAR ====================
        self.sidebar = tk.Frame(self.root, bg="#0A192F", width=220)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar.pack_propagate(False)

        tk.Label(self.sidebar, text="Library App", font=("Arial", 18, "bold"), bg="#0A192F", fg="white", pady=15).pack(fill=tk.X, pady=(10, 20))

        menus = [
            ("Dashboard", "🎯", "Dashboard"),
            ("Manage Books", "📚", "Manage_Books"),
            ("Issue & Return", "📖", "Issue_Return"),
            
        ]

        self.nav_buttons = {}
        for text, icon, page_name in menus:
            btn = tk.Button(self.sidebar, text=f"  {icon}   {text}", font=("Arial", 12), bg="#0A192F", fg="#b0bec5",
                            bd=0, anchor="w", activebackground="#112240", activeforeground="white",
                            cursor="hand2", pady=15, padx=20, command=lambda p=page_name: self.switch_page(p))
            btn.pack(fill=tk.X)
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg="#112240", fg="white"))
            btn.bind("<Leave>", lambda e, b=btn, p=page_name: self.handle_hover_leave(b, p))
            self.nav_buttons[page_name] = btn

        # ==================== MAIN CONTENT CONTAINER ====================
        self.main_area = tk.Frame(self.root, bg="#f4f6f9")
        self.main_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    def handle_hover_leave(self, btn, page_name):
        if hasattr(self, 'current_page') and self.current_page == page_name:
            btn.config(bg="#112240", fg="white") 
        else:
            btn.config(bg="#0A192F", fg="#b0bec5")

    def switch_page(self, page_name):
        if page_name == "Logout":
            if messagebox.askyesno("Exit", "Are you sure you want to exit?"):
                self.root.destroy()
            return

        self.current_page = page_name

        for name, btn in self.nav_buttons.items():
            if name == page_name:
                btn.config(bg="#112240", fg="white")
            else:
                btn.config(bg="#0A192F", fg="#b0bec5")

        for widget in self.main_area.winfo_children():
            widget.destroy()

        if page_name == "Dashboard":
            self.render_dashboard()
        elif page_name == "Manage_Books":
            self.render_manage_books()
        elif page_name == "Issue_Return":
            self.render_issue_return()

    # ==================== PAGE 1: DASHBOARD ====================
    def render_dashboard(self):
        canvas = tk.Canvas(self.main_area, bg="#f4f6f9", highlightthickness=0)
        scroll_y = ttk.Scrollbar(self.main_area, orient="vertical", command=canvas.yview)
        
        dash_frame = tk.Frame(canvas, bg="#f4f6f9")
        
        canvas.create_window((0, 0), window=dash_frame, anchor="nw", width=self.root.winfo_screenwidth()-250)
        canvas.configure(yscrollcommand=scroll_y.set)
        
        dash_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)

        header = tk.Frame(dash_frame, bg="white", height=80)
        header.pack(fill=tk.X)
        tk.Label(header, text="Dashboard Overview", font=("Arial", 18, "bold"), bg="white", fg="#333", pady=20, padx=20).pack(side=tk.LEFT)

        stats_frame = tk.Frame(dash_frame, bg="#f4f6f9", pady=20, padx=20)
        stats_frame.pack(fill=tk.X)

        self.cur.execute("SELECT COUNT(*) FROM books")
        total_books = self.cur.fetchone()[0]
        self.cur.execute("SELECT COUNT(*) FROM books WHERE status='Issued'")
        issued_books = self.cur.fetchone()[0]
        available_books = total_books - issued_books

        self.create_stat_card(stats_frame, "Total Books", total_books, "#0d6efd", 0)
        self.create_stat_card(stats_frame, "Issued Books", issued_books, "#ffc107", 1)
        self.create_stat_card(stats_frame, "Available Books", available_books, "#28a745", 2)

        self.render_charts(dash_frame, available_books, issued_books)

        table_container = tk.Frame(dash_frame, bg="white", padx=20, pady=20)
        table_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        tk.Label(table_container, text="Recent Library Records", font=("Arial", 14, "bold"), bg="white").pack(anchor="w", pady=(0,10))
        self.create_table(table_container)
        self.fetch_data()

    def create_stat_card(self, parent, title, value, color, col):
        card = tk.Frame(parent, bg=color, width=300, height=120)
        card.grid(row=0, column=col, padx=15)
        card.grid_propagate(False)
        card.pack_propagate(False)
        tk.Label(card, text=title, font=("Arial", 14), bg=color, fg="white", pady=15).pack()
        tk.Label(card, text=str(value), font=("Arial", 28, "bold"), bg=color, fg="white").pack()

    def render_charts(self, parent, available, issued):
        chart_frame = tk.Frame(parent, bg="#f4f6f9", pady=10, padx=20)
        chart_frame.pack(fill=tk.BOTH, expand=True)
        
        # FIXED: Distributed weight evenly so charts don't get cut off
        chart_frame.columnconfigure(0, weight=1)
        chart_frame.columnconfigure(1, weight=1)
        chart_frame.columnconfigure(2, weight=1)

        plt.rcParams.update({'font.size': 8})

        # 1. PIE CHART
        fig1 = Figure(figsize=(3.5, 3), dpi=100)
        ax1 = fig1.add_subplot(111)
        if available == 0 and issued == 0:
            ax1.pie([1], labels=["No Data"], colors=["#d3d3d3"])
        else:
            ax1.pie([available, issued], labels=["Available", "Issued"], autopct='%1.1f%%', colors=["#28a745", "#ffc107"])
        ax1.set_title("Book Status")
        
        canvas1 = FigureCanvasTkAgg(fig1, master=chart_frame)
        canvas1.get_tk_widget().grid(row=0, column=0, sticky="nsew", padx=10)

        # 2. BAR CHART
        self.cur.execute("SELECT year, COUNT(*) FROM books GROUP BY year ORDER BY year DESC LIMIT 5")
        year_data = self.cur.fetchall()
        
        fig2 = Figure(figsize=(3.5, 3), dpi=100)
        ax2 = fig2.add_subplot(111)
        if not year_data:
            ax2.bar(["No Data"], [0], color="#0d6efd")
        else:
            years = [str(row[0]) for row in year_data]
            counts = [row[1] for row in year_data]
            ax2.bar(years, counts, color="#0d6efd")
        ax2.set_title("Books by Year")
        
        canvas2 = FigureCanvasTkAgg(fig2, master=chart_frame)
        canvas2.get_tk_widget().grid(row=0, column=1, sticky="nsew", padx=10)

        

    # ==================== PAGE 2: MANAGE BOOKS ====================
    def render_manage_books(self):
        header = tk.Frame(self.main_area, bg="white", height=60)
        header.pack(fill=tk.X)
        tk.Label(header, text="Manage Books Library", font=("Arial", 18, "bold"), bg="white", fg="#333", pady=15, padx=20).pack(side=tk.LEFT)

        form_frame = tk.Frame(self.main_area, bg="white", padx=20, pady=15)
        form_frame.pack(fill=tk.X, padx=20, pady=10)

        # FIXED: Better grid spacing to prevent overlapping
        self.create_input(form_frame, "ISBN No:", 0, 0, self.isbn_var)
        self.create_input(form_frame, "Book Title:", 0, 1, self.title_var)
        self.create_input(form_frame, "Author:", 0, 2, self.author_var)
        self.create_input(form_frame, "Published Year:", 0, 3, self.year_var)

        btn_frame = tk.Frame(form_frame, bg="white")
        btn_frame.grid(row=1, column=0, columnspan=4, pady=(25, 10), sticky="w")

        self.style_btn(btn_frame, "➕ Add Book", "#28a745", self.add_book)
        self.style_btn(btn_frame, "✏️ Update Book", "#0d6efd", self.update_book)
        self.style_btn(btn_frame, "🗑️ Delete Book", "#dc3545", self.delete_book)
        self.style_btn(btn_frame, "🧹 Clear Fields", "#6c757d", self.clear_fields)

        table_container = tk.Frame(self.main_area, bg="white", padx=20, pady=10)
        table_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        self.create_table(table_container)
        self.fetch_data()

    # ==================== PAGE 3: ISSUE / RETURN ====================
    def render_issue_return(self):
        header = tk.Frame(self.main_area, bg="white", height=60)
        header.pack(fill=tk.X)
        tk.Label(header, text="Issue & Return Books", font=("Arial", 18, "bold"), bg="white", fg="#333", pady=15, padx=20).pack(side=tk.LEFT)

        top_info_frame = tk.Frame(self.main_area, bg="white", padx=20, pady=10)
        top_info_frame.pack(fill=tk.X, padx=20, pady=(10, 0))
        tk.Label(top_info_frame, text="Select a book from the table below, enter Student Name, and click Issue.", font=("Arial", 11, "italic"), bg="white", fg="#666").pack(anchor="w")

        form_frame = tk.Frame(self.main_area, bg="white", padx=20, pady=10)
        form_frame.pack(fill=tk.X, padx=20)

        # FIXED: Used new grid layout system for Issue/Return to completely avoid overlap
        self.create_input(form_frame, "Selected Book (Read Only):", 0, 0, self.title_var, readonly=True)
        self.create_input(form_frame, "Student Name:", 0, 1, self.student_var)

        btn_frame = tk.Frame(form_frame, bg="white")
        btn_frame.grid(row=1, column=0, columnspan=2, pady=(25, 10), sticky="w")

        self.style_btn(btn_frame, "📖 Issue Book", "#ffc107", self.issue_book, fg="black")
        self.style_btn(btn_frame, "🔙 Return Book", "#6f42c1", self.return_book)
        self.style_btn(btn_frame, "📥 Download Record", "#17a2b8", self.download_details)

        table_container = tk.Frame(self.main_area, bg="white", padx=20, pady=10)
        table_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        self.create_table(table_container)
        self.fetch_data()

    # ==================== HELPER UI METHODS ====================
    def create_input(self, parent, label_text, row, col, var, readonly=False):
        # FIXED: Grouped Label and Entry inside a single frame container to stop overlapping
        container = tk.Frame(parent, bg="white")
        container.grid(row=row, column=col, padx=10, pady=5, sticky="w")
        
        tk.Label(container, text=label_text, font=("Arial", 10, "bold"), bg="white", fg="#555").pack(anchor="w", pady=(0, 5))
        state = "readonly" if readonly else "normal"
        entry = tk.Entry(container, textvariable=var, font=("Arial", 12), bg="#f8f9fa", bd=1, relief="solid", width=28, state=state)
        entry.pack(anchor="w")

    def style_btn(self, parent, text, color, cmd, fg="white"):
        btn = tk.Button(parent, text=text, command=cmd, bg=color, fg=fg, font=("Arial", 10, "bold"), bd=0, cursor="hand2", padx=20, pady=8)
        btn.pack(side=tk.LEFT, padx=(10, 5))

    def create_table(self, parent):
        scroll_y = ttk.Scrollbar(parent, orient=tk.VERTICAL)
        scroll_x = ttk.Scrollbar(parent, orient=tk.HORIZONTAL)
        self.book_table = ttk.Treeview(parent, columns=("id", "title", "author", "year", "isbn", "status", "issued_to"), 
                                       yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        scroll_y.config(command=self.book_table.yview)
        scroll_x.config(command=self.book_table.xview)

        headers = ["DB Id", "Book Name", "Author", "Year", "ISBN", "Status", "Issued To"]
        for col, text in zip(self.book_table["columns"], headers):
            self.book_table.heading(col, text=text, anchor="center")
            self.book_table.column(col, anchor="center", stretch=True, width=120)

        self.book_table["show"] = "headings"
        self.book_table.column("id", width=60)
        self.book_table.column("title", width=250)
        self.book_table.pack(fill=tk.BOTH, expand=1)
        self.book_table.bind("<ButtonRelease-1>", self.get_cursor)

    # ==================== BACKEND LOGIC ====================
    def add_book(self):
        title = self.title_var.get()
        author = self.author_var.get()
        isbn = self.isbn_var.get().strip()

        if title == "" or author == "":
            messagebox.showerror("Error", "Title & Author are required!")
            return

        # NAYA FEATURE: Check duplicate ISBN before adding
        if isbn != "":
            self.cur.execute("SELECT * FROM books WHERE isbn=?", (isbn,))
            existing_book = self.cur.fetchone()
            if existing_book:
                messagebox.showerror("Error", f"A book with ISBN '{isbn}' already exists! Cannot add duplicate.")
                return

        self.cur.execute("INSERT INTO books (title, author, year, isbn, status, issued_to) VALUES (?, ?, ?, ?, 'Available', '')",
                         (title, author, self.year_var.get(), isbn))
        self.conn.commit()
        self.fetch_data()
        self.clear_fields()
        messagebox.showinfo("Success", "Book added successfully!")

    def fetch_data(self):
        if hasattr(self, 'book_table') and self.book_table.winfo_exists():
            self.cur.execute("SELECT * FROM books")
            rows = self.cur.fetchall()
            self.book_table.delete(*self.book_table.get_children())
            for row in rows:
                self.book_table.insert('', tk.END, values=row)

    def clear_fields(self):
        self.title_var.set("")
        self.author_var.set("")
        self.year_var.set("")
        self.isbn_var.set("")
        self.student_var.set("")
        if hasattr(self, 'selected_id'): del self.selected_id

    def get_cursor(self, event):
        cursor_row = self.book_table.focus()
        contents = self.book_table.item(cursor_row)
        row = contents['values']
        if row:
            self.selected_id = row[0]
            self.title_var.set(row[1])
            self.author_var.set(row[2])
            self.year_var.set(row[3])
            self.isbn_var.set(row[4])
            self.current_status = row[5]
            self.student_var.set(row[6] if row[6] else "")

    def update_book(self):
        if hasattr(self, 'selected_id'):
            isbn = self.isbn_var.get().strip()
            
            # NAYA FEATURE: Check duplicate ISBN while updating (apni khudki book ID ko chhod kar)
            if isbn != "":
                self.cur.execute("SELECT id FROM books WHERE isbn=? AND id!=?", (isbn, self.selected_id))
                existing_book = self.cur.fetchone()
                if existing_book:
                    messagebox.showerror("Error", f"Another book with ISBN '{isbn}' already exists! Try a different ISBN.")
                    return

            self.cur.execute("UPDATE books SET title=?, author=?, year=?, isbn=? WHERE id=?",
                             (self.title_var.get(), self.author_var.get(), self.year_var.get(), isbn, self.selected_id))
            self.conn.commit()
            self.fetch_data()
            self.clear_fields()
            messagebox.showinfo("Success", "Book Updated!")

    def delete_book(self):
        if hasattr(self, 'selected_id'):
            self.cur.execute("DELETE FROM books WHERE id=?", (self.selected_id,))
            self.conn.commit()
            self.fetch_data()
            self.clear_fields()
            messagebox.showinfo("Success", "Book Deleted!")

    def issue_book(self):
        if not hasattr(self, 'selected_id') or self.student_var.get() == "":
            messagebox.showerror("Error", "Select a book from the table and enter student name!")
            return
        if self.current_status == "Issued":
            messagebox.showwarning("Warning", "Book is already issued!")
        else:
            self.cur.execute("UPDATE books SET status='Issued', issued_to=? WHERE id=?", (self.student_var.get(), self.selected_id))
            self.conn.commit()
            self.fetch_data()
            self.clear_fields()
            messagebox.showinfo("Success", "Book Issued!")

    def return_book(self):
        if hasattr(self, 'selected_id'):
            self.cur.execute("UPDATE books SET status='Available', issued_to='' WHERE id=?", (self.selected_id,))
            self.conn.commit()
            self.fetch_data()
            self.clear_fields()
            messagebox.showinfo("Success", "Book Returned!")

    def download_details(self):
        self.cur.execute("SELECT * FROM books")
        rows = self.cur.fetchall()
        if not rows:
            messagebox.showerror("Error", "No data to download!")
            return
        filepath = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Files", "*.csv")], title="Save Report")
        if filepath:
            with open(filepath, mode='w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["ID", "Book Title", "Author", "Year", "ISBN", "Status", "Issued To"])
                writer.writerows(rows)
            messagebox.showinfo("Success", "Report Downloaded Successfully!")

if __name__ == "__main__":
    root = tk.Tk()
    app = LibraryManagementSystem(root)
    root.mainloop()
