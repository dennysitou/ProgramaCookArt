import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from PIL import Image, ImageTk
import sqlite3
from datetime import datetime
import os
import random

# =========================================================
# CONSTANTES Y CONFIGURACIÓN DE ESTILO
# =========================================================
COLOR_DORADO = "#C6A74F"
COLOR_FONDO = "#F5F5F5"
COLOR_HEADER = "#2C3E50"
WIDTH = 1000
HEIGHT = 700
ICON_SIZE_SMALL = 25
ICON_SIZE_MEDIUM = 40
ROLES = ["Jefe", "Administrador", "Cocinero", "Repartidor", "Cliente"]


# =========================================================
# 1. DBManager: Gestión de Base de Datos SQLite3
# =========================================================
class DBManager:

    def __init__(self, db_path="cookart_data.db"):
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        self.create_tables()
        self.initial_data()

    def create_tables(self):
        # Tabla de Usuarios
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Usuarios (
                id INTEGER PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                rol TEXT NOT NULL,
                nombre TEXT
            )
        """)
        # Tabla de Productos
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Productos (
                id INTEGER PRIMARY KEY,
                nombre TEXT UNIQUE NOT NULL,
                precio REAL NOT NULL,
                stock INTEGER NOT NULL,
                activo BOOLEAN
            )
        """)
        # Tabla de Pedidos
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Pedidos (
                id INTEGER PRIMARY KEY,
                cliente_id INTEGER,
                fecha_pedido TEXT,
                estado TEXT NOT NULL, -- Recibido, Preparando, Listo, Entregado
                total REAL,
                repartidor_id INTEGER,
                direccion_entrega TEXT
            )
        """)
        # Tabla de Inventario (Ingredientes)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Inventario (
                id INTEGER PRIMARY KEY,
                nombre_ingrediente TEXT UNIQUE NOT NULL,
                cantidad REAL NOT NULL,
                unidad TEXT NOT NULL,
                nivel_minimo REAL,
                ultima_actualizacion TEXT
            )
        """)
        self.conn.commit()

    def initial_data(self):
        users = [
            ('jefe', '123', 'Jefe', 'Juan Pérez'),
            ('admin', '123', 'Administrador', 'Ana Gómez'),
            ('cocinero', '123', 'Cocinero', 'Carlos Ruiz'),
            ('repartidor', '123', 'Repartidor', 'Elena Díaz'),
            ('cliente', '123', 'Cliente', 'Fernando López'),
        ]
        inventory = [
            ('Harina', 5.0, 'kg', 10.0),  # Alerta inicial
            ('Azúcar', 20.0, 'kg', 5.0),
            ('Mantequilla', 2.0, 'kg', 5.0),  # Alerta inicial
        ]
        products = [
            ('Pastel de Chocolate', 15.50, 50, True),
            ('Cheesecake', 12.00, 30, True),
            ('Galletas de Avena', 5.00, 100, True),
        ]
        orders = [
            (5, str(datetime.now()), 'Recibido', 27.50, None, 'Calle Falsa 123'),
            (5, str(datetime.now()), 'Preparando', 12.00, None, 'Av. Siempre Viva 742'),
        ]

        try:
            self.cursor.executemany("INSERT INTO Usuarios (username, password, rol, nombre) VALUES (?, ?, ?, ?)", users)
            # Agregando ultima_actualizacion para ser consistentes con la tabla
            self.cursor.executemany(
                "INSERT INTO Inventario (nombre_ingrediente, cantidad, unidad, nivel_minimo, ultima_actualizacion) VALUES (?, ?, ?, ?, ?)",
                [(name, qty, unit, min_qty, str(datetime.now())) for name, qty, unit, min_qty in inventory])
            self.cursor.executemany("INSERT INTO Productos (nombre, precio, stock, activo) VALUES (?, ?, ?, ?)",
                                    products)
            self.cursor.executemany(
                "INSERT INTO Pedidos (cliente_id, fecha_pedido, estado, total, repartidor_id, direccion_entrega) VALUES (?, ?, ?, ?, ?, ?)",
                orders)
            self.conn.commit()
        except sqlite3.IntegrityError:
            pass

    # FUNCIONES CRUD GENÉRICAS
    def execute_query(self, query, params=(), fetch_one=False, fetch_all=False):
        self.cursor.execute(query, params)
        self.conn.commit()
        if fetch_one:
            return self.cursor.fetchone()
        if fetch_all:
            return self.cursor.fetchall()
        return self.cursor.lastrowid

    # USUARIOS
    def get_user(self, username, password):
        # Retorna: (id, rol, nombre)
        return self.execute_query("SELECT id, rol, nombre FROM Usuarios WHERE username = ? AND password = ?",
                                  (username, password), fetch_one=True)

    def get_all_users(self):
        # Retorna: (id, username, rol, nombre)
        return self.execute_query("SELECT id, username, rol, nombre FROM Usuarios", fetch_all=True)

    def add_user(self, username, password, rol, nombre):
        try:
            self.execute_query("INSERT INTO Usuarios (username, password, rol, nombre) VALUES (?, ?, ?, ?)",
                               (username, password, rol, nombre))
            return True
        except sqlite3.IntegrityError:
            return False

    # PRODUCTOS
    def get_all_products(self):
        # Retorna: (id, nombre, precio, stock, activo)
        return self.execute_query("SELECT id, nombre, precio, stock, activo FROM Productos", fetch_all=True)

    def add_product(self, nombre, precio, stock, activo):
        try:
            self.execute_query("INSERT INTO Productos (nombre, precio, stock, activo) VALUES (?, ?, ?, ?)",
                               (nombre, precio, stock, activo))
            return True
        except sqlite3.IntegrityError:
            return False

    def update_product(self, id, nombre, precio, stock, activo):
        self.execute_query("UPDATE Productos SET nombre=?, precio=?, stock=?, activo=? WHERE id=?",
                           (nombre, precio, stock, activo, id))

    def delete_product(self, id):
        self.execute_query("DELETE FROM Productos WHERE id=?", (id,))

    # PEDIDOS
    def get_orders_by_status(self, status):
        # Retorna: (id, fecha_pedido, total, direccion_entrega)
        return self.execute_query("SELECT id, fecha_pedido, total, direccion_entrega FROM Pedidos WHERE estado = ?",
                                  (status,), fetch_all=True)

    def update_order_status(self, order_id, new_status, repartidor_id=None):
        if new_status == 'Preparando' and repartidor_id:
            # Asignación y cambio de estado
            self.execute_query("UPDATE Pedidos SET estado = ?, repartidor_id = ? WHERE id = ?",
                               (new_status, repartidor_id, order_id))
        else:
            self.execute_query("UPDATE Pedidos SET estado = ? WHERE id = ?", (new_status, order_id))

    # INVENTARIO
    def get_inventory_alerts(self):
        # Retorna: (nombre_ingrediente, cantidad, nivel_minimo, unidad)
        return self.execute_query(
            "SELECT nombre_ingrediente, cantidad, nivel_minimo, unidad FROM Inventario WHERE cantidad < nivel_minimo",
            fetch_all=True)

    def close(self):
        self.conn.close()


# =========================================================
# 2. AppController: Lógica del Negocio
# =========================================================
class AppController:

    def __init__(self):
        self.db = DBManager()

    # LÓGICA TRANSVERSAL
    def authenticate_user(self, username, password):
        user_data = self.db.get_user(username, password)
        if user_data:
            user_id, rol, nombre = user_data
            return {'id': user_id, 'rol': rol, 'nombre': nombre}
        return None

    # LÓGICA ADMIN
    def get_user_management_data(self):
        return self.db.get_all_users()

    def create_new_user(self, username, password, rol, nombre):
        return self.db.add_user(username, password, rol, nombre)

    def get_product_data(self):
        return self.db.get_all_products()

    def create_product(self, nombre, precio, stock, activo):
        return self.db.add_product(nombre, precio, stock, activo)

    def modify_product(self, id, nombre, precio, stock, activo):
        self.db.update_product(id, nombre, precio, stock, activo)

    def remove_product(self, id):
        self.db.delete_product(id)

    # LÓGICA JEFE
    def check_stock_alerts(self):
        return self.db.get_inventory_alerts()

    # LÓGICA COCINERO
    def get_pending_orders(self):
        # Cocinero solo ve pedidos en estado 'Preparando'
        return self.db.get_orders_by_status('Preparando')

    def complete_preparation(self, order_id):
        # El cocinero marca el pedido como 'Listo'
        self.db.update_order_status(order_id, 'Listo')

    # LÓGICA REPARTIDOR
    def get_ready_orders(self):
        # Repartidor ve los pedidos 'Listos' para recoger
        return self.db.get_orders_by_status('Listo')

    def confirm_delivery(self, order_id):
        # El repartidor marca el pedido como 'Entregado'
        self.db.update_order_status(order_id, 'Entregado')


# =========================================================
# 3. CookArtApp: Interfaz Gráfica Tkinter (VISTA)
# =========================================================
class CookArtApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Sistema Cook Art - Gestión de Pedidos")
        self.geometry(f"{WIDTH}x{HEIGHT}")
        self.resizable(False, False)

        self.controller = AppController()
        self.current_user = None

        self.setup_style()
        self.image_cache = self.load_images()

        if not self.image_cache.get('login_bg'):
            messagebox.showwarning("Advertencia",
                                   "No se pudo cargar la imagen de fondo de login. Verifique 'pantalla_login.png' en la carpeta raíz.")

        self.show_login_frame()

    # --- MÉTODOS DE CONFIGURACIÓN Y UTILIDAD ---
    def setup_style(self):
        s = ttk.Style()
        s.theme_use('clam')

        s.configure('Dorado.TButton', font=('Montserrat', 12, 'bold'), background=COLOR_DORADO, foreground='white',
                    relief='flat', padding=10)
        s.map('Dorado.TButton', background=[('active', '#D5B36A')])

        s.configure('Main.TFrame', background=COLOR_FONDO)
        s.configure('Header.TFrame', background=COLOR_HEADER)
        s.configure('Nav.TFrame', background='#EAEAEA')
        s.configure('Modern.TLabel', background=COLOR_FONDO, font=('Montserrat', 10))
        s.configure('Treeview.Heading', font=('Montserrat', 10, 'bold'), background='#D0D0D0')

    def load_images(self):
        image_data = {}
        BASE_DIR = "imagenes/"

        NAME_MAP = {
            'login_bg': 'pantalla_login.png',
            'icon_login': 'icono_inicio.png',
            'icon_logout': 'icono_cerrarsesion.png',
            'icon_user_mgmt': 'icono_configuracion.png',
            'icon_product_edit': 'icono_controlcalidad.png',
            'icon_stock_alert': 'icono_verificaringredientes.png',
            'icon_add': 'icono_crear.png',
            'icon_delete': 'icono_eliminar.png',
            'icon_edit': 'icono_editar.png',
            'icon_cocinero': 'icon_cocinero.png',
            'icon_repartidor': 'icon_repartidor.png',
            'icon_cliente': 'icon_cliente.png',
            'icon_assign_delivery': 'icono_pedidourgente.png',
            'icon_jefe': 'icon_jefe.png',
            'icon_receta': 'icono_cocinarplatillo.png',
            'icon_address': 'icono_entrega.png',
        }

        def load_and_resize(filename, size=None):
            try:
                img = Image.open(BASE_DIR + filename)
                if size:
                    img = img.resize(size, Image.LANCZOS)
                return ImageTk.PhotoImage(img)
            except FileNotFoundError:
                return None

        for code_name, file_name in NAME_MAP.items():
            if code_name == 'login_bg':
                size = (WIDTH, HEIGHT)
            elif code_name in ['icon_user_mgmt', 'icon_product_edit', 'icon_stock_alert', 'icon_cocinero',
                               'icon_repartidor', 'icon_cliente', 'icon_assign_delivery', 'icon_jefe',
                               'icon_receta', 'icon_address']:
                size = (ICON_SIZE_MEDIUM, ICON_SIZE_MEDIUM)
            else:
                size = (ICON_SIZE_SMALL, ICON_SIZE_SMALL)

            image_data[code_name] = load_and_resize(file_name, size)

        return image_data

    def clear_frame(self):
        for widget in self.winfo_children():
            widget.destroy()

    def display_info_panel(self, title):
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        tk.Label(self.content_frame, text=f"Módulo: {title}",
                 font=('Montserrat', 20, 'bold'), bg=COLOR_FONDO, fg=COLOR_DORADO).pack(pady=50)
        tk.Label(self.content_frame,
                 text="Funcionalidad implementada a nivel de estructura. Aquí se mostrarían los detalles de la consulta.",
                 font=('Montserrat', 12), bg=COLOR_FONDO, fg='gray').pack(pady=10)

    # =========================================================
    # VISTAS DE NAVEGACIÓN Y LOGIN
    # =========================================================

    def show_login_frame(self):
        self.clear_frame()
        main_frame = ttk.Frame(self, style='Main.TFrame')
        main_frame.pack(fill='both', expand=True)

        bg_label = tk.Label(main_frame, image=self.image_cache.get('login_bg'), bg='white')
        if not self.image_cache.get('login_bg'):
            bg_label.config(text="Fondo Faltante", width=WIDTH, height=HEIGHT, fg='gray')
        bg_label.place(x=0, y=0, relwidth=1, relheight=1)

        login_form = ttk.Frame(main_frame, padding=40, style='Main.TFrame')
        login_form.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        tk.Label(login_form, text="Cook Art Login", font=('Montserrat', 24, 'bold'), fg=COLOR_DORADO,
                 bg=COLOR_FONDO).pack(pady=20)

        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()

        user_frame = ttk.Frame(login_form, style='Main.TFrame')
        user_frame.pack(pady=5)
        if self.image_cache.get('icon_login'):
            tk.Label(user_frame, image=self.image_cache.get('icon_login'), bg=COLOR_FONDO).pack(side=tk.LEFT,
                                                                                                padx=5)
        ttk.Entry(user_frame, textvariable=self.username_var, width=30, font=('Arial', 14)).pack(side=tk.LEFT)

        pass_frame = ttk.Frame(login_form, style='Main.TFrame')
        pass_frame.pack(pady=5)
        if self.image_cache.get('icon_login'):
            tk.Label(pass_frame, image=self.image_cache.get('icon_login'), bg=COLOR_FONDO).pack(side=tk.LEFT,
                                                                                                padx=5)
        ttk.Entry(pass_frame, textvariable=self.password_var, show="*", width=30, font=('Arial', 14)).pack(
            side=tk.LEFT)

        ttk.Button(login_form, text="ACCEDER", style='Dorado.TButton', command=self.handle_login).pack(pady=30)

    def handle_login(self):
        username = self.username_var.get()
        password = self.password_var.get()

        user_info = self.controller.authenticate_user(username, password)

        if user_info:
            self.current_user = user_info
            self.show_main_panel(user_info['rol'])
        else:
            messagebox.showerror("Error de Login", "Usuario o contraseña incorrectos.")

    def show_main_panel(self, rol):
        self.clear_frame()

        main_frame = ttk.Frame(self, style='Main.TFrame')
        main_frame.pack(fill='both', expand=True)

        main_frame.grid_columnconfigure(0, weight=2)
        main_frame.grid_columnconfigure(1, weight=8)
        main_frame.grid_rowconfigure(0, weight=1)

        # MENÚ DE NAVEGACIÓN LATERAL (NAV FRAME)
        nav_frame = ttk.Frame(main_frame, style='Nav.TFrame')
        nav_frame.grid(row=0, column=0, sticky="nsew")

        tk.Label(nav_frame, text=f"Bienvenido, {self.current_user['nombre']}", font=('Montserrat', 12, 'italic'),
                 bg='#EAEAEA', fg='gray50').pack(pady=(20, 5), padx=10, fill='x')
        tk.Label(nav_frame, text=f"{rol.upper()}", font=('Montserrat', 18, 'bold'), bg='#EAEAEA',
                 fg=COLOR_DORADO).pack(
            pady=(0, 20), padx=10, fill='x')

        self.content_frame = ttk.Frame(main_frame, style='Main.TFrame', padding=20)
        self.content_frame.grid(row=0, column=1, sticky="nsew")

        # Botones de navegación lateral
        self.load_nav_buttons(nav_frame, rol)

        # Botón Cerrar Sesión
        ttk.Button(nav_frame, text="Cerrar Sesión", image=self.image_cache.get('icon_logout'), compound=tk.LEFT,
                   style='Dorado.TButton', command=self.show_login_frame).pack(side=tk.BOTTOM, fill='x', padx=10,
                                                                               pady=20)

    def load_nav_buttons(self, nav_frame, rol):
        for widget in nav_frame.winfo_children():
            if isinstance(widget, ttk.Button):
                widget.destroy()

        nav_map = {
            'Administrador': [
                ("Usuarios (CRUD)", 'icon_user_mgmt', self.show_user_management),
                ("Productos (CRUD)", 'icon_product_edit', self.show_product_management),
                ("Gestionar Pedidos", 'icon_assign_delivery',
                 lambda: self.display_info_panel("Asignación de Repartidores")),
            ],
            'Jefe': [
                ("Alertas de Stock", 'icon_stock_alert', self.show_inventory_alerts),
                ("Supervisar Ventas", 'icon_jefe', lambda: self.display_info_panel("Análisis de Tendencias")),
                ("Controlar Inventario", 'icon_product_edit',
                 lambda: self.display_info_panel("Gestión de Inventario (CRUD)")),
            ],
            'Cocinero': [
                ("Preparar Pedido", 'icon_cocinero', self.show_cook_preparation),
                ("Ver Recetas", 'icon_receta', lambda: self.display_info_panel("Consulta de Recetas")),
            ],
            'Repartidor': [
                ("Recibir Pedido", 'icon_repartidor', self.show_delivery_orders),
                ("Ver Dirección/Ruta", 'icon_address', lambda: self.display_info_panel("Mapa y Rutas")),
            ],
            'Cliente': [
                ("Ver Productos", 'icon_cliente', lambda: self.display_info_panel("Catálogo de Productos")),
                ("Realizar Pedido", 'icon_cliente', lambda: self.display_info_panel("Crear Pedido")),
                ("Consultar Estado", 'icon_cliente', lambda: self.display_info_panel("Seguimiento de Orden")),
            ]
        }

        if rol in nav_map:
            for text, icon_name, command in nav_map[rol]:
                img = self.image_cache.get(icon_name)
                ttk.Button(nav_frame, text=text, image=img, compound=tk.LEFT,
                           style='Dorado.TButton', command=command).pack(fill='x', padx=10, pady=5)

            if nav_map[rol]:
                nav_map[rol][0][2]()

    # ------------------ ADMIN: GESTIÓN DE USUARIOS ------------------
    def show_user_management(self):
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        tk.Label(self.content_frame, text="ADMINISTRACIÓN DE CUENTAS", font=('Montserrat', 16, 'bold'),
                 bg=COLOR_FONDO,
                 fg=COLOR_DORADO).pack(pady=10)

        action_frame = ttk.Frame(self.content_frame, style='Main.TFrame')
        action_frame.pack(pady=10, anchor='w')

        ttk.Button(action_frame, text="Añadir Nuevo Usuario", image=self.image_cache.get('icon_add'),
                   compound=tk.LEFT,
                   style='Dorado.TButton', command=self.open_add_user_dialog).pack(side=tk.LEFT, padx=5)

        self.user_tree = ttk.Treeview(self.content_frame, columns=("ID", "Nombre", "Rol", "Usuario"),
                                      show="headings",
                                      style='Treeview')
        self.user_tree.heading("ID", text="ID");
        self.user_tree.heading("Nombre", text="NOMBRE");
        self.user_tree.heading("Rol", text="ROL");
        self.user_tree.heading("Usuario", text="USERNAME")
        self.user_tree.column("ID", width=50, anchor=tk.CENTER);
        self.user_tree.column("Nombre", width=200, anchor=tk.W);
        self.user_tree.column("Rol", width=150, anchor=tk.CENTER);
        self.user_tree.column("Usuario", width=150, anchor=tk.W)

        self.load_user_data()

        self.user_tree.pack(fill='both', expand=True, pady=10)

    def load_user_data(self):
        for item in self.user_tree.get_children(): self.user_tree.delete(item)
        users = self.controller.get_user_management_data()
        for user in users:
            self.user_tree.insert("", tk.END, values=(user[0], user[3], user[2], user[1]))

    def open_add_user_dialog(self):
        dialog = tk.Toplevel(self);
        dialog.title("Añadir Usuario");
        dialog.geometry("350x300")

        tk.Label(dialog, text="Nombre:").pack(pady=5);
        nombre_entry = ttk.Entry(dialog);
        nombre_entry.pack()
        tk.Label(dialog, text="Username:").pack(pady=5);
        username_entry = ttk.Entry(dialog);
        username_entry.pack()
        tk.Label(dialog, text="Contraseña:").pack(pady=5);
        password_entry = ttk.Entry(dialog, show="*");
        password_entry.pack()

        tk.Label(dialog, text="Rol:").pack(pady=5)
        rol_var = tk.StringVar(dialog);
        rol_var.set(ROLES[0])
        rol_menu = ttk.Combobox(dialog, textvariable=rol_var, values=ROLES)
        rol_menu.pack()

        def save_user():
            if not all([nombre_entry.get(), username_entry.get(), password_entry.get()]):
                messagebox.showerror("Error", "Todos los campos son obligatorios", parent=dialog);
                return
            success = self.controller.create_new_user(username_entry.get(), password_entry.get(), rol_var.get(),
                                                      nombre_entry.get())

            if success:
                messagebox.showinfo("Éxito", "Usuario añadido correctamente.", parent=dialog)
                dialog.destroy();
                self.load_user_data()
            else:
                messagebox.showerror("Error", "El nombre de usuario ya existe.", parent=dialog)

        ttk.Button(dialog, text="Guardar", style='Dorado.TButton', command=save_user).pack(pady=20)

    # ------------------ ADMIN: GESTIÓN DE PRODUCTOS ------------------

    def show_product_management(self):
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        tk.Label(self.content_frame, text="ADMINISTRACIÓN DE PRODUCTOS", font=('Montserrat', 16, 'bold'),
                 bg=COLOR_FONDO, fg=COLOR_DORADO).pack(pady=10)

        action_frame = ttk.Frame(self.content_frame, style='Main.TFrame')
        action_frame.pack(pady=10, anchor='w')

        # Botón Añadir (CORREGIDO: llama a open_product_dialog sin argumentos)
        ttk.Button(action_frame, text="Añadir Producto", image=self.image_cache.get('icon_add'), compound=tk.LEFT,
                   style='Dorado.TButton', command=lambda: self.open_product_dialog()).pack(side=tk.LEFT, padx=5)

        # Botón Editar (CORREGIDO: usa is_edit=True)
        ttk.Button(action_frame, text="Editar Producto", image=self.image_cache.get('icon_edit'), compound=tk.LEFT,
                   style='Dorado.TButton', command=lambda: self.open_product_dialog(is_edit=True)).pack(
            side=tk.LEFT, padx=5)

        # Botón Eliminar (CORREGIDO: llama directamente al método)
        ttk.Button(action_frame, text="Eliminar Producto", image=self.image_cache.get('icon_delete'),
                   compound=tk.LEFT,
                   style='Dorado.TButton', command=self.delete_product_action).pack(
            side=tk.LEFT, padx=5)

        self.product_tree = ttk.Treeview(self.content_frame, columns=("ID", "Nombre", "Precio", "Stock", "Activo"),
                                         show="headings", style='Treeview')
        self.product_tree.heading("ID", text="ID");
        self.product_tree.heading("Nombre", text="PRODUCTO");
        self.product_tree.heading("Precio", text="PRECIO");
        self.product_tree.heading("Stock", text="STOCK");
        self.product_tree.heading("Activo", text="ACTIVO")
        self.product_tree.column("ID", width=50, anchor=tk.CENTER);
        self.product_tree.column("Nombre", width=250, anchor=tk.W);
        self.product_tree.column("Precio", width=100, anchor=tk.CENTER);
        self.product_tree.column("Stock", width=80, anchor=tk.CENTER);
        self.product_tree.column("Activo", width=80, anchor=tk.CENTER)

        self.load_product_data()
        self.product_tree.pack(fill='both', expand=True, pady=10)

    def load_product_data(self):
        for item in self.product_tree.get_children():
            self.product_tree.delete(item)
        products = self.controller.get_product_data()
        for p in products:
            activo_text = "Sí" if p[4] else "No"
            self.product_tree.insert("", tk.END, values=(p[0], p[1], f"${p[2]:.2f}", p[3], activo_text))

    # MÉTODO CORREGIDO (Estaba anidado y duplicado)
    def open_product_dialog(self, is_edit=False):
        dialog = tk.Toplevel(self);
        dialog.geometry("350x350")
        product_id = None

        if is_edit:
            if not hasattr(self, 'product_tree') or not self.product_tree:
                messagebox.showerror("Error", "La tabla de productos no está cargada correctamente.");
                return

            selected_item = self.product_tree.focus()
            if not selected_item:
                messagebox.showerror("Error", "Seleccione un producto para editar.");
                return

            values = self.product_tree.item(selected_item, 'values')
            product_id = values[0]
            dialog.title("Editar Producto")
        else:
            dialog.title("Añadir Producto")

        tk.Label(dialog, text="Nombre:").pack(pady=5);
        nombre_entry = ttk.Entry(dialog);
        nombre_entry.pack()
        tk.Label(dialog, text="Precio ($):").pack(pady=5);
        precio_entry = ttk.Entry(dialog);
        precio_entry.pack()
        tk.Label(dialog, text="Stock:").pack(pady=5);
        stock_entry = ttk.Entry(dialog);
        stock_entry.pack()
        tk.Label(dialog, text="Activo:").pack(pady=5)
        activo_var = tk.BooleanVar(dialog);
        activo_check = ttk.Checkbutton(dialog, variable=activo_var);
        activo_check.pack()

        if is_edit:
            nombre_entry.insert(0, values[1])
            precio_entry.insert(0, str(values[2]).replace('$', ''))
            stock_entry.insert(0, values[3])
            activo_var.set(True if values[4] == 'Sí' else False)

        def save_product():
            try:
                precio = float(precio_entry.get())
                stock = int(stock_entry.get())
            except ValueError:
                messagebox.showerror("Error", "Precio y Stock deben ser números válidos.", parent=dialog);
                return

            nombre = nombre_entry.get()
            activo = activo_var.get()

            if not nombre:
                messagebox.showerror("Error", "El nombre del producto es obligatorio.", parent=dialog);
                return

            if is_edit:
                self.controller.modify_product(product_id, nombre, precio, stock, activo)
                messagebox.showinfo("Éxito", "Producto actualizado.", parent=dialog)
            else:
                success = self.controller.create_product(nombre, precio, stock, activo)
                if success:
                    messagebox.showinfo("Éxito", "Producto añadido.", parent=dialog)
                else:
                    messagebox.showerror("Error", "Error al añadir. ¿Nombre ya existe?", parent=dialog)

            dialog.destroy();
            self.load_product_data()

        ttk.Button(dialog, text="Guardar", style='Dorado.TButton', command=save_product).pack(pady=20)

    # MÉTODO CORREGIDO (Estaba anidado)
    def delete_product_action(self):
        if not hasattr(self, 'product_tree'):
            messagebox.showerror("Error", "La tabla de productos no está cargada.");
            return

        selected_item = self.product_tree.focus()
        if not selected_item:
            messagebox.showerror("Error", "Seleccione un producto para eliminar.");
            return

        try:
            values = self.product_tree.item(selected_item, 'values')
            product_id = values[0]
            product_name = values[1]
        except IndexError:
            messagebox.showerror("Error", "Error al obtener datos del producto seleccionado.");
            return

        if messagebox.askyesno("Confirmar Eliminación",
                               f"¿Está seguro de eliminar el producto '{product_name}'?"):
            self.controller.remove_product(product_id)
            messagebox.showinfo("Éxito", "Producto eliminado correctamente.");
            self.load_product_data()
# ------------------ JEFE: ALERTAS DE INVENTARIO ------------------
    def show_inventory_alerts(self):
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        tk.Label(self.content_frame, text="ALERTAS DE BAJO STOCK", font=('Montserrat', 16, 'bold'),
                 bg=COLOR_FONDO, fg='red').pack(pady=10)

        alerts = self.controller.check_stock_alerts()

        if not alerts:
            tk.Label(self.content_frame, text="Inventario en niveles óptimos.", font=('Montserrat', 14),
                     bg=COLOR_FONDO).pack(pady=50)
            return

        tree = ttk.Treeview(self.content_frame, columns=("Ingrediente", "Stock Actual", "Nivel Mínimo", "Unidad"),
                            show="headings", style='Treeview')
        tree.heading("Ingrediente", text="INGREDIENTE");
        tree.heading("Stock Actual", text="STOCK ACTUAL");
        tree.heading("Nivel Mínimo", text="NIVEL MÍNIMO");
        tree.heading("Unidad", text="UNIDAD")
        tree.column("Ingrediente", width=250, anchor=tk.W);
        tree.column("Stock Actual", width=150, anchor=tk.CENTER);
        tree.column("Nivel Mínimo", width=150, anchor=tk.CENTER);
        tree.column("Unidad", width=100, anchor=tk.CENTER)

        for item in alerts:
            tree.insert("", tk.END, values=(item[0], item[1], item[2], item[3]), tags=('alert',))

        tree.tag_configure('alert', background='#FFDDDD', foreground='red')
        tree.pack(fill='both', expand=True, pady=10)


    # ------------------ COCINERO: PREPARACIÓN ------------------
    def show_cook_preparation(self):
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        tk.Label(self.content_frame, text="PEDIDOS EN PREPARACIÓN", font=('Montserrat', 16, 'bold'), bg=COLOR_FONDO,
                 fg=COLOR_DORADO).pack(pady=10)

        orders = self.controller.get_pending_orders()

        if not orders:
            tk.Label(self.content_frame, text="No hay pedidos pendientes de preparación.", font=('Montserrat', 14),
                     bg=COLOR_FONDO).pack(pady=50)
            return

        tree = ttk.Treeview(self.content_frame, columns=("ID", "Fecha", "Total", "Direccion"), show="headings",
                            style='Treeview')
        tree.heading("ID", text="ID");
        tree.heading("Fecha", text="FECHA");
        tree.heading("Total", text="TOTAL");
        tree.heading("Direccion", text="DIRECCIÓN")
        tree.column("ID", width=50, anchor=tk.CENTER);
        tree.column("Fecha", width=180, anchor=tk.CENTER);
        tree.column("Total", width=100, anchor=tk.CENTER);
        tree.column("Direccion", width=300, anchor=tk.W)

        for order in orders:
            # Manejo seguro del formato de fecha
            fecha_display = order[1][:16] if isinstance(order[1], str) and len(order[1]) >= 16 else str(order[1])
            tree.insert("", tk.END, values=(order[0], fecha_display, f"${order[2]:.2f}", order[3]))
        tree.pack(fill='both', expand=True, pady=10)

        def complete_order():
            selected_item = tree.focus()
            if not selected_item:
                messagebox.showerror("Error", "Seleccione un pedido completado.");
                return

            order_id = tree.item(selected_item, 'values')[0]
            self.controller.complete_preparation(order_id)
            messagebox.showinfo("Éxito", f"Pedido #{order_id} marcado como LISTO para entrega.");
            self.show_cook_preparation()

        ttk.Button(self.content_frame, text="Marcar como LISTO para Entrega", style='Dorado.TButton',
                   command=complete_order).pack(pady=10)

    # ------------------ REPARTIDOR: ENTREGAS ------------------
    def show_delivery_orders(self):
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        tk.Label(self.content_frame, text="PEDIDOS LISTOS PARA RECOGER", font=('Montserrat', 16, 'bold'),
                 bg=COLOR_FONDO, fg=COLOR_DORADO).pack(pady=10)

        orders = self.controller.get_ready_orders()

        if not orders:
            tk.Label(self.content_frame, text="No hay pedidos LISTOS para recoger.", font=('Montserrat', 14),
                     bg=COLOR_FONDO).pack(pady=50)
            return

        tree = ttk.Treeview(self.content_frame, columns=("ID", "Fecha", "Total", "Direccion"), show="headings",
                            style='Treeview')
        tree.heading("ID", text="ID");
        tree.heading("Fecha", text="FECHA");
        tree.heading("Total", text="TOTAL");
        tree.heading("Direccion", text="DIRECCIÓN")
        tree.column("ID", width=50, anchor=tk.CENTER);
        tree.column("Fecha", width=180, anchor=tk.CENTER);
        tree.column("Total", width=100, anchor=tk.CENTER);
        tree.column("Direccion", width=300, anchor=tk.W)

        for order in orders:
            # Manejo seguro del formato de fecha
            fecha_display = order[1][:16] if isinstance(order[1], str) and len(order[1]) >= 16 else str(order[1])
            tree.insert("", tk.END, values=(order[0], fecha_display, f"${order[2]:.2f}", order[3]))
        tree.pack(fill='both', expand=True, pady=10)

        def deliver_order():
            selected_item = tree.focus()
            if not selected_item:
                messagebox.showerror("Error", "Seleccione un pedido entregado.");
                return

            order_id = tree.item(selected_item, 'values')[0]
            self.controller.confirm_delivery(order_id)
            messagebox.showinfo("Éxito", f"Pedido #{order_id} marcado como ENTREGADO y completado.");
            self.show_delivery_orders()

        ttk.Button(self.content_frame, text="Confirmar Entrega (Entrega/Firma)", style='Dorado.TButton',
                   command=deliver_order).pack(pady=10)

# Final de la clase CookArtApp
# Agrega esta llave de cierre al final de la clase en tu archivo.
# }

# =========================================================
# PUNTO DE ENTRADA
# =========================================================

if __name__ == '__main__':
    # Creando la carpeta 'imagenes/' si no existe
    if not os.path.exists("imagenes"):
        os.makedirs("imagenes")

    app = CookArtApp()
    app.mainloop()

