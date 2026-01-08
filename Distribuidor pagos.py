import os
import re
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PyPDF2 import PdfReader
from datetime import datetime
import time


class ClasificadorContratosApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Clasificador de Contratos (Comprobantes de Pago) - Sistema Becas UCE")
        self.root.geometry("1100x700")

        self.carpeta_contratos = tk.StringVar()
        self.carpeta_destino = tk.StringVar()
        self.resultados = []
        self.tiempo_inicio = None
        self.tiempo_fin = None

        # --- Frame superior: rutas ---
        frame_top = tk.Frame(root, bg="#f0f0f0", pady=5)
        frame_top.pack(pady=10, padx=10, fill="x")

        # Carpeta con archivos XXXXXXXXXX.pdf (cédulas)
        tk.Label(frame_top, text="Carpeta con Contratos (PDFs):", bg="#f0f0f0", 
                 font=("Arial", 9, "bold")).grid(row=0, column=0, padx=5, pady=8, sticky="e")
        tk.Entry(frame_top, textvariable=self.carpeta_contratos, width=60).grid(
            row=0, column=1, padx=5, pady=8)
        tk.Button(frame_top, text="Buscar...", command=self.seleccionar_carpeta_contratos).grid(
            row=0, column=2, padx=5, pady=8)

        # Carpeta destino con subcarpetas X_CEDULA_APELLIDOS_NOMBRES
        tk.Label(frame_top, text="Carpeta destino (con subcarpetas):", bg="#f0f0f0", 
                 font=("Arial", 9, "bold")).grid(row=1, column=0, padx=5, pady=8, sticky="e")
        tk.Entry(frame_top, textvariable=self.carpeta_destino, width=60).grid(
            row=1, column=1, padx=5, pady=8)
        tk.Button(frame_top, text="Buscar...", command=self.seleccionar_carpeta_destino).grid(
            row=1, column=2, padx=5, pady=8)

        # --- Frame medio: opciones y botón ---
        frame_options = tk.Frame(root)
        frame_options.pack(pady=10)

        self.var_copiar = tk.BooleanVar(value=True)
        tk.Checkbutton(frame_options, text="Copiar archivos (mantener originales)", 
                       variable=self.var_copiar, font=("Arial", 9)).pack(side="left", padx=10)

        tk.Button(frame_options, text="🚀 Clasificar y Distribuir Contratos", 
                  bg="#007bff", fg="white", font=("Arial", 11, "bold"), 
                  command=self.clasificar_contratos).pack(side="left", padx=20)

        # --- Frame resultados ---
        frame_results = tk.Frame(root)
        frame_results.pack(pady=10, padx=10, fill="both", expand=True)

        tk.Label(frame_results, text="Resultados del procesamiento:", 
                 font=("Arial", 10, "bold")).pack(anchor="w", pady=5)

        # Treeview para resultados
        columns = ("Archivo", "Nombre Extraído", "Periodo", "Método", "Carpeta Destino", "Estado")
        self.tree = ttk.Treeview(frame_results, columns=columns, show="headings", height=14)
        
        self.tree.heading("Archivo", text="Archivo")
        self.tree.heading("Nombre Extraído", text="Nombre Extraído")
        self.tree.heading("Periodo", text="Periodo")
        self.tree.heading("Método", text="Método Búsqueda")
        self.tree.heading("Carpeta Destino", text="Carpeta Destino")
        self.tree.heading("Estado", text="Estado")
        
        self.tree.column("Archivo", width=130)
        self.tree.column("Nombre Extraído", width=180)
        self.tree.column("Periodo", width=120)
        self.tree.column("Método", width=110)
        self.tree.column("Carpeta Destino", width=270)
        self.tree.column("Estado", width=110)
        
        scrollbar = ttk.Scrollbar(frame_results, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # --- Frame inferior: estadísticas y botones ---
        frame_bottom = tk.Frame(root, bg="#e9ecef", pady=8)
        frame_bottom.pack(pady=5, fill="x", padx=10)

        self.label_stats = tk.Label(frame_bottom, text="Esperando archivos...", 
                                     font=("Arial", 9, "bold"), fg="#6c757d", bg="#e9ecef")
        self.label_stats.pack(side="left", padx=15)

        tk.Button(frame_bottom, text="📊 Exportar Log Detallado", bg="#17a2b8", fg="white",
                  font=("Arial", 9, "bold"), command=self.exportar_log).pack(side="right", padx=5)
        tk.Button(frame_bottom, text="Limpiar", command=self.limpiar_resultados).pack(
            side="right", padx=5)

        # Progress bar
        self.progress = ttk.Progressbar(root, length=1050, mode='determinate')
        self.progress.pack(pady=8, padx=10)

        self.label_progreso = tk.Label(root, text="", font=("Arial", 8), fg="gray")
        self.label_progreso.pack()


    def seleccionar_carpeta_contratos(self):
        path = filedialog.askdirectory(title="Carpeta con archivos de contratos (PDFs)")
        if path:
            self.carpeta_contratos.set(path)


    def seleccionar_carpeta_destino(self):
        path = filedialog.askdirectory(title="Carpeta raíz con subcarpetas X_CEDULA_APELLIDOS_NOMBRES")
        if path:
            self.carpeta_destino.set(path)


    def extraer_datos_contrato(self, pdf_path):
        """Extrae TODOS los datos del comprobante de pago"""
        try:
            reader = PdfReader(pdf_path)
            texto_completo = ""
            
            for page in reader.pages:
                texto = page.extract_text()
                if texto:
                    texto_completo += texto + "\n"

            if not texto_completo.strip():
                return None

            texto_original = texto_completo
            texto_limpio = re.sub(r'[ \t]+', ' ', texto_completo)
            
            datos = {
                'ejercicio': None,
                'no_cur': None,
                'cuenta_monetaria': None,
                'nombre_completo': None,
                'periodo': None,
                'facultad': None,
                'oficio': None,
                'descripcion_completa': None
            }

            # EXTRAER EJERCICIO
            match_ejercicio = re.search(r'Ejercicio\s*:\s*(\d{4})', texto_limpio, re.IGNORECASE)
            if match_ejercicio:
                datos['ejercicio'] = match_ejercicio.group(1)

            # EXTRAER No. CUR
            match_cur = re.search(r'No\.\s*CUR\s*:\s*(\d+)', texto_limpio, re.IGNORECASE)
            if match_cur:
                datos['no_cur'] = match_cur.group(1)

            # EXTRAER CUENTA MONETARIA
            match_cuenta = re.search(r'Cuenta\s+Monetaria\s+No\.\s*:\s*(\d+)', texto_limpio, re.IGNORECASE)
            if match_cuenta:
                datos['cuenta_monetaria'] = match_cuenta.group(1)

            # EXTRAER DESCRIPCIÓN
            match_descripcion = re.search(
                r'CYD\s*[\r\n]+\s*([A-ZÑÁÉÍÓÚ][\s\S]*?)(?=[\r\n]+\s*\d{10,}|[\r\n]+\s*Monto:)',
                texto_original,
                re.MULTILINE
            )
            
            if match_descripcion:
                descripcion_raw = match_descripcion.group(1).strip()
                datos['descripcion_completa'] = re.sub(r'\s+', ' ', descripcion_raw)
            else:
                match_desc2 = re.search(
                    r'CYD\s+([A-ZÑÁÉÍÓÚ].*?)(?=\d{10,}|Monto:|$)',
                    texto_limpio,
                    re.IGNORECASE
                )
                if match_desc2:
                    datos['descripcion_completa'] = match_desc2.group(1).strip()

            if datos['descripcion_completa']:
                # EXTRAER NOMBRE - 4 palabras seguidas de .-
                nombre_match = re.search(
                    r'([A-ZÑÁÉÍÓÚ]+\s+[A-ZÑÁÉÍÓÚ]+\s+[A-ZÑÁÉÍÓÚ]+\s+[A-ZÑÁÉÍÓÚ]+)\s*\.-',
                    datos['descripcion_completa']
                )
                
                if nombre_match:
                    datos['nombre_completo'] = nombre_match.group(1).strip()
                else:
                    match_nombre_original = re.search(
                        r'CYD\s*[\r\n]+\s*([A-ZÑÁÉÍÓÚ]+\s+[A-ZÑÁÉÍÓÚ]+\s+[A-ZÑÁÉÍÓÚ]+\s+[A-ZÑÁÉÍÓÚ]+)',
                        texto_original,
                        re.MULTILINE
                    )
                    if match_nombre_original:
                        datos['nombre_completo'] = match_nombre_original.group(1).strip()

                # EXTRAER PERIODO
                periodo_encontrado = False
                
                if not periodo_encontrado:
                    periodo_match = re.search(
                        r'(?:PERIODO\s+)?([A-Z]{3})\s*(\d{4})\s*[-–]\s*([A-Z]{3})\s*(\d{4})',
                        datos['descripcion_completa'],
                        re.IGNORECASE
                    )
                    if periodo_match:
                        mes1 = periodo_match.group(1).upper()
                        año1 = periodo_match.group(2)
                        mes2 = periodo_match.group(3).upper()
                        año2 = periodo_match.group(4)
                        datos['periodo'] = f"{mes1}{año1}-{mes2} {año2}"
                        periodo_encontrado = True
                
                if not periodo_encontrado:
                    periodo_match2 = re.search(
                        r'(?:PERIODO\s+)?([A-Z]{3,5})\s*[-–]\s*([A-Z]{3,5})\.\s+(\d{4})',
                        datos['descripcion_completa'],
                        re.IGNORECASE
                    )
                    if periodo_match2:
                        mes1 = periodo_match2.group(1).upper()[:3]
                        mes2 = periodo_match2.group(2).upper()[:3]
                        año = periodo_match2.group(3)
                        datos['periodo'] = f"{mes1}-{mes2} {año}"
                        periodo_encontrado = True
                
                if not periodo_encontrado:
                    periodo_match3 = re.search(
                        r'([A-Z]{3})(\d{4})\s*[-–]\s*([A-Z]{3})\s+(\d{4})',
                        datos['descripcion_completa'],
                        re.IGNORECASE
                    )
                    if periodo_match3:
                        mes1 = periodo_match3.group(1).upper()
                        año1 = periodo_match3.group(2)
                        mes2 = periodo_match3.group(3).upper()
                        año2 = periodo_match3.group(4)
                        datos['periodo'] = f"{mes1}{año1}-{mes2} {año2}"
                        periodo_encontrado = True
                
                if not periodo_encontrado:
                    periodo_match4 = re.search(
                        r'([A-Z]{3,5})(\d{4})\s*[-–]\s*([A-Z]{3,5})(\d{4})',
                        datos['descripcion_completa'],
                        re.IGNORECASE
                    )
                    if periodo_match4:
                        mes1 = periodo_match4.group(1).upper()[:3]
                        año1 = periodo_match4.group(2)
                        mes2 = periodo_match4.group(3).upper()[:3]
                        año2 = periodo_match4.group(4)
                        datos['periodo'] = f"{mes1}{año1}-{mes2}{año2}"
                        periodo_encontrado = True
                
                if not periodo_encontrado:
                    periodo_match5 = re.search(
                        r'([A-Z]{3,5})\s*(\d{4})',
                        datos['descripcion_completa'],
                        re.IGNORECASE
                    )
                    if periodo_match5:
                        mes = periodo_match5.group(1).upper()[:3]
                        año = periodo_match5.group(2)
                        datos['periodo'] = f"{mes}{año}"
                        periodo_encontrado = True

                # EXTRAER FACULTAD
                fac_match = re.search(
                    r'FAC\.\s+([A-ZÑÁÉÍÓÚ][A-ZÑÁÉÍÓÚ\s,]+?)(?:\.|,\s*PEDIDO|,\s*DIR|$)',
                    datos['descripcion_completa'],
                    re.IGNORECASE
                )
                if fac_match:
                    facultad_raw = fac_match.group(1).strip()
                    facultad_limpia = re.sub(r'\s+', ' ', facultad_raw.replace(',', '').strip())
                    datos['facultad'] = f"FAC. {facultad_limpia}"

                # EXTRAER OFICIO
                oficio_match = re.search(
                    r'OF\.\s+(UCE-[A-Z]+-\d{4}-\d+-[OM])',
                    datos['descripcion_completa'],
                    re.IGNORECASE
                )
                if oficio_match:
                    datos['oficio'] = oficio_match.group(1)

            # FALLBACK para nombre
            if not datos['nombre_completo']:
                match_nombre_global = re.search(
                    r'CYD\s*[\r\n]+\s*([A-ZÑÁÉÍÓÚ]+\s+[A-ZÑÁÉÍÓÚ]+\s+[A-ZÑÁÉÍÓÚ]+\s+[A-ZÑÁÉÍÓÚ]+)',
                    texto_original,
                    re.MULTILINE
                )
                if match_nombre_global:
                    datos['nombre_completo'] = match_nombre_global.group(1).strip()

            return datos

        except Exception as e:
            print(f"❌ ERROR extrayendo datos de {pdf_path}: {e}")
            import traceback
            traceback.print_exc()
            return None


    def normalizar_nombre(self, nombre):
        """Normaliza nombre (sin tildes, mayúsculas)"""
        if not nombre:
            return ""
            
        replacements = {
            'Á': 'A', 'É': 'E', 'Í': 'I', 'Ó': 'O', 'Ú': 'U',
            'á': 'A', 'é': 'E', 'í': 'I', 'ó': 'O', 'ú': 'U',
            'Ñ': 'N', 'ñ': 'N'
        }
        
        nombre_normalizado = nombre.upper()
        for old, new in replacements.items():
            nombre_normalizado = nombre_normalizado.replace(old, new)
        
        return ' '.join(nombre_normalizado.split())


    def extraer_cedula_de_carpeta(self, nombre_carpeta):
        """Extrae la cédula de una carpeta con formato: N_XXXXXXXXXX_APELLIDOS_NOMBRES"""
        match = re.search(r'^\d+_(\d{10})_', nombre_carpeta)
        if match:
            return match.group(1)
        return None


    def extraer_nombre_de_carpeta(self, nombre_carpeta):
        """Extrae el nombre de una carpeta con formato: N_XXXXXXXXXX_APELLIDOS_NOMBRES"""
        match = re.search(r'^\d+_\d{10}_(.*)', nombre_carpeta)
        if match:
            nombre_con_guiones = match.group(1)
            nombre_limpio = nombre_con_guiones.replace('_', ' ')
            return nombre_limpio
        return None


    def buscar_carpeta_doble_criterio(self, cedula_archivo, nombre_extraido, carpeta_raiz):
        """Busca carpeta usando DOBLE CRITERIO: cédula y nombre"""
        if not cedula_archivo and not nombre_extraido:
            return None, None, None, {}
        
        resultados = []
        
        for root_dir, dirs, files in os.walk(carpeta_raiz):
            for dir_name in dirs:
                cedula_carpeta = self.extraer_cedula_de_carpeta(dir_name)
                nombre_carpeta = self.extraer_nombre_de_carpeta(dir_name)
                
                match_cedula = False
                match_nombre = False
                
                if cedula_archivo and cedula_carpeta:
                    if cedula_archivo == cedula_carpeta:
                        match_cedula = True
                
                if nombre_extraido and nombre_carpeta:
                    partes_extraido = nombre_extraido.split()
                    
                    if len(partes_extraido) >= 2:
                        partes_norm_extraido = [self.normalizar_nombre(p) for p in partes_extraido]
                        nombre_carpeta_norm = self.normalizar_nombre(nombre_carpeta)
                        
                        todas_coinciden = all(parte in nombre_carpeta_norm for parte in partes_norm_extraido)
                        
                        if todas_coinciden:
                            match_nombre = True
                
                if match_cedula or match_nombre:
                    metodo = ""
                    if match_cedula and match_nombre:
                        metodo = "AMBOS"
                    elif match_cedula:
                        metodo = "CEDULA"
                    elif match_nombre:
                        metodo = "NOMBRE"
                    
                    resultados.append({
                        'ruta': os.path.join(root_dir, dir_name),
                        'nombre': dir_name,
                        'metodo': metodo,
                        'cedula_carpeta': cedula_carpeta,
                        'nombre_carpeta': nombre_carpeta,
                        'match_cedula': match_cedula,
                        'match_nombre': match_nombre
                    })
        
        if not resultados:
            return None, None, None, {}
        
        resultados_ordenados = sorted(resultados, key=lambda x: (
            0 if x['metodo'] == 'AMBOS' else (1 if x['metodo'] == 'CEDULA' else 2)
        ))
        
        mejor_resultado = resultados_ordenados[0]
        
        validacion = {
            'cedula_concuerda': mejor_resultado['match_cedula'],
            'nombre_concuerda': mejor_resultado['match_nombre'],
            'advertencias': []
        }
        
        if mejor_resultado['match_cedula'] and not mejor_resultado['match_nombre']:
            if nombre_extraido:
                validacion['advertencias'].append(
                    f"⚠️ ADVERTENCIA: Carpeta encontrada por CÉDULA, pero el NOMBRE no concuerda\n" +
                    f"   Nombre extraído PDF: {nombre_extraido}\n" +
                    f"   Nombre en carpeta:   {mejor_resultado['nombre_carpeta']}"
                )
        
        if mejor_resultado['match_nombre'] and not mejor_resultado['match_cedula']:
            if cedula_archivo:
                validacion['advertencias'].append(
                    f"⚠️ ADVERTENCIA: Carpeta encontrada por NOMBRE, pero la CÉDULA no concuerda\n" +
                    f"   Cédula archivo:   {cedula_archivo}\n" +
                    f"   Cédula en carpeta: {mejor_resultado['cedula_carpeta']}"
                )
        
        return mejor_resultado['ruta'], mejor_resultado['nombre'], mejor_resultado['metodo'], validacion


    def obtener_max_numero_carpeta(self, carpeta_raiz):
        """Obtiene el número máximo usado en las carpetas existentes"""
        max_num = 0
        for root_dir, dirs, files in os.walk(carpeta_raiz):
            for dir_name in dirs:
                match = re.search(r'^(\d+)_\d{10}_', dir_name)
                if match:
                    num = int(match.group(1))
                    if num > max_num:
                        max_num = num
        return max_num


    def crear_carpetas_faltantes(self, personas_sin_carpeta, carpeta_raiz):
        """Crea carpetas para las personas sin carpeta, agrupadas de 100 en 100"""
        if not personas_sin_carpeta:
            messagebox.showinfo("Info", "No hay personas sin carpeta.")
            return
        
        # Obtener el siguiente número disponible
        max_num = self.obtener_max_numero_carpeta(carpeta_raiz)
        siguiente_num = max_num + 1
        
        # Ordenar personas por cédula
        personas_ordenadas = sorted(personas_sin_carpeta, key=lambda x: x['cedula'])
        
        total_personas = len(personas_ordenadas)
        carpetas_creadas = 0
        carpetas_principales = []
        
        # Crear carpetas agrupadas de 100 en 100
        for i in range(0, total_personas, 100):
            lote = personas_ordenadas[i:i+100]
            
            # Crear carpeta principal para este lote
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            nombre_carpeta_principal = f"NUEVAS_CARPETAS_{siguiente_num}_to_{siguiente_num + len(lote) - 1}_{timestamp}"
            ruta_carpeta_principal = os.path.join(carpeta_raiz, nombre_carpeta_principal)
            os.makedirs(ruta_carpeta_principal, exist_ok=True)
            carpetas_principales.append(ruta_carpeta_principal)
            
            # Crear subcarpetas dentro del lote
            for persona in lote:
                cedula = persona['cedula']
                nombre = persona['nombre_completo']
                
                # Convertir nombre a formato de carpeta (guiones bajos, sin tildes)
                nombre_carpeta = self.normalizar_nombre(nombre).replace(' ', '_')
                
                # Formato: N_CEDULA_NOMBRE
                nombre_subcarpeta = f"{siguiente_num}_{cedula}_{nombre_carpeta}"
                ruta_subcarpeta = os.path.join(ruta_carpeta_principal, nombre_subcarpeta)
                
                try:
                    os.makedirs(ruta_subcarpeta, exist_ok=True)
                    carpetas_creadas += 1
                    siguiente_num += 1
                except Exception as e:
                    print(f"Error creando carpeta {nombre_subcarpeta}: {e}")
        
        # Mostrar resumen
        mensaje = f"✅ CARPETAS CREADAS EXITOSAMENTE\n\n"
        mensaje += f"Total de carpetas creadas: {carpetas_creadas}\n"
        mensaje += f"Agrupadas en {len(carpetas_principales)} carpeta(s) principal(es)\n\n"
        mensaje += "Ubicaciones:\n"
        for carpeta in carpetas_principales:
            mensaje += f"- {os.path.basename(carpeta)}\n"
        
        messagebox.showinfo("✅ Carpetas Creadas", mensaje)


    def clasificar_contratos(self):
        carpeta_contratos = self.carpeta_contratos.get()
        carpeta_dest = self.carpeta_destino.get()

        if not os.path.isdir(carpeta_contratos):
            messagebox.showerror("Error", "Selecciona la carpeta con archivos de contratos")
            return

        if not os.path.isdir(carpeta_dest):
            messagebox.showerror("Error", "Selecciona la carpeta raíz de destino")
            return

        self.limpiar_resultados()

        archivos_pdf = []
        for root_dir, dirs, files in os.walk(carpeta_contratos):
            for file in files:
                if file.lower().endswith('.pdf') and re.match(r'^\d{10}\.pdf$', file):
                    archivos_pdf.append(os.path.join(root_dir, file))

        if not archivos_pdf:
            messagebox.showwarning("Advertencia", 
                                   "No se encontraron archivos PDF con formato XXXXXXXXXX.pdf")
            return

        # Iniciar temporizador
        self.tiempo_inicio = time.time()

        total = len(archivos_pdf)
        self.progress['maximum'] = total
        self.progress['value'] = 0

        procesados = 0
        exitosos = 0
        sin_carpeta = 0
        errores_extraccion = 0
        errores_io = 0
        con_advertencias = 0

        log_resultados = []

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        carpeta_sin_carpeta = os.path.join(
            os.path.dirname(carpeta_contratos),
            f"SIN_CARPETA_{timestamp}"
        )
        carpeta_errores = os.path.join(
            os.path.dirname(carpeta_contratos),
            f"ERROR_LECTURA_{timestamp}"
        )

        for idx, ruta_archivo in enumerate(archivos_pdf):
            archivo = os.path.basename(ruta_archivo)
            cedula = os.path.splitext(archivo)[0]
            
            self.label_progreso.config(
                text=f"Procesando {idx+1}/{total}: {archivo}",
                fg="blue")
            self.root.update_idletasks()

            datos = self.extraer_datos_contrato(ruta_archivo)
            
            if not datos:
                self.tree.insert("", "end", 
                                values=(archivo, "❌ ERROR LECTURA", "-", "-", "-", "ERROR"),
                                tags=("error",))
                log_resultados.append({
                    'archivo': archivo,
                    'cedula': cedula,
                    'ejercicio': None,
                    'no_cur': None,
                    'cuenta_monetaria': None,
                    'nombre_completo': None,
                    'periodo': None,
                    'facultad': None,
                    'oficio': None,
                    'carpeta_destino': None,
                    'carpeta_nombre': None,
                    'metodo_busqueda': None,
                    'validacion': {},
                    'estado': 'ERROR_LECTURA_PDF',
                    'prioridad': 4,
                    'ruta_original': ruta_archivo
                })
                errores_extraccion += 1
                procesados += 1
                self.progress['value'] = procesados
                continue

            if not datos['nombre_completo']:
                periodo_corto = (datos.get('periodo', '-') or '-')[:20]
                self.tree.insert("", "end", 
                                values=(archivo, "❌ NO EXTRAÍDO", periodo_corto, "-", "-", "ERROR"),
                                tags=("error",))
                log_resultados.append({
                    'archivo': archivo,
                    'cedula': cedula,
                    'ejercicio': datos.get('ejercicio'),
                    'no_cur': datos.get('no_cur'),
                    'cuenta_monetaria': datos.get('cuenta_monetaria'),
                    'nombre_completo': None,
                    'periodo': datos.get('periodo'),
                    'facultad': datos.get('facultad'),
                    'oficio': datos.get('oficio'),
                    'carpeta_destino': None,
                    'carpeta_nombre': None,
                    'metodo_busqueda': None,
                    'validacion': {},
                    'estado': 'ERROR_NOMBRE_NO_EXTRAIDO',
                    'prioridad': 4,
                    'ruta_original': ruta_archivo
                })
                errores_extraccion += 1
                procesados += 1
                self.progress['value'] = procesados
                continue

            carpeta_destino_final, carpeta_nombre, metodo, validacion = self.buscar_carpeta_doble_criterio(
                cedula, 
                datos['nombre_completo'], 
                carpeta_dest
            )

            if not carpeta_destino_final:
                periodo_corto = (datos.get('periodo', '-') or '-')[:20]
                self.tree.insert("", "end", 
                                values=(archivo, datos['nombre_completo'], periodo_corto, 
                                       "❌", "NO ENCONTRADA", "SIN CARPETA"),
                                tags=("warning",))
                log_resultados.append({
                    'archivo': archivo,
                    'cedula': cedula,
                    'ejercicio': datos['ejercicio'],
                    'no_cur': datos['no_cur'],
                    'cuenta_monetaria': datos['cuenta_monetaria'],
                    'nombre_completo': datos['nombre_completo'],
                    'periodo': datos['periodo'],
                    'facultad': datos['facultad'],
                    'oficio': datos['oficio'],
                    'carpeta_destino': None,
                    'carpeta_nombre': None,
                    'metodo_busqueda': None,
                    'validacion': {},
                    'estado': 'SIN_CARPETA',
                    'prioridad': 2,
                    'ruta_original': ruta_archivo
                })
                sin_carpeta += 1
                procesados += 1
                self.progress['value'] = procesados
                continue

            nuevo_nombre = f"P_{cedula}.pdf"
            ruta_destino = os.path.join(carpeta_destino_final, nuevo_nombre)

            try:
                if self.var_copiar.get():
                    shutil.copy2(ruta_archivo, ruta_destino)
                    accion = "COPIADO"
                else:
                    shutil.move(ruta_archivo, ruta_destino)
                    accion = "MOVIDO"

                carpeta_rel = os.path.relpath(carpeta_destino_final, carpeta_dest)
                periodo_corto = (datos.get('periodo', '-') or '-')[:20]
                
                tiene_advertencias = len(validacion.get('advertencias', [])) > 0
                tag = "warning" if tiene_advertencias else "success"
                
                if tiene_advertencias:
                    con_advertencias += 1
                
                self.tree.insert("", "end", 
                                values=(archivo, datos['nombre_completo'], periodo_corto,
                                       metodo, carpeta_rel, f"✓ {accion}"),
                                tags=(tag,))
                
                log_resultados.append({
                    'archivo': archivo,
                    'cedula': cedula,
                    'ejercicio': datos['ejercicio'],
                    'no_cur': datos['no_cur'],
                    'cuenta_monetaria': datos['cuenta_monetaria'],
                    'nombre_completo': datos['nombre_completo'],
                    'periodo': datos['periodo'],
                    'facultad': datos['facultad'],
                    'oficio': datos['oficio'],
                    'carpeta_destino': carpeta_rel,
                    'carpeta_nombre': carpeta_nombre,
                    'metodo_busqueda': metodo,
                    'validacion': validacion,
                    'estado': accion,
                    'prioridad': 1,
                    'ruta_original': ruta_archivo
                })
                exitosos += 1

            except Exception as e:
                carpeta_rel = os.path.relpath(carpeta_destino_final, carpeta_dest)
                periodo_corto = (datos.get('periodo', '-') or '-')[:20]
                
                self.tree.insert("", "end", 
                                values=(archivo, datos['nombre_completo'], periodo_corto,
                                       metodo, carpeta_rel, "❌ ERROR I/O"),
                                tags=("error",))
                
                log_resultados.append({
                    'archivo': archivo,
                    'cedula': cedula,
                    'ejercicio': datos['ejercicio'],
                    'no_cur': datos['no_cur'],
                    'cuenta_monetaria': datos['cuenta_monetaria'],
                    'nombre_completo': datos['nombre_completo'],
                    'periodo': datos['periodo'],
                    'facultad': datos['facultad'],
                    'oficio': datos['oficio'],
                    'carpeta_destino': carpeta_rel,
                    'carpeta_nombre': carpeta_nombre,
                    'metodo_busqueda': metodo,
                    'validacion': validacion,
                    'estado': f'ERROR_IO: {str(e)[:50]}',
                    'prioridad': 3,
                    'ruta_original': ruta_archivo
                })
                errores_io += 1

            procesados += 1
            self.progress['value'] = procesados

        # Finalizar temporizador
        self.tiempo_fin = time.time()

        # Separar archivos sin carpeta y errores
        archivos_sin_carpeta = [r for r in log_resultados if r['estado'] == 'SIN_CARPETA']
        archivos_con_error = [r for r in log_resultados if r['prioridad'] == 4]

        # Copiar a carpeta SIN_CARPETA
        if archivos_sin_carpeta:
            os.makedirs(carpeta_sin_carpeta, exist_ok=True)
            for registro in archivos_sin_carpeta:
                try:
                    shutil.copy2(registro['ruta_original'], 
                               os.path.join(carpeta_sin_carpeta, registro['archivo']))
                except:
                    pass

        # Copiar a carpeta ERROR_LECTURA
        if archivos_con_error:
            os.makedirs(carpeta_errores, exist_ok=True)
            for registro in archivos_con_error:
                try:
                    shutil.copy2(registro['ruta_original'], 
                               os.path.join(carpeta_errores, registro['archivo']))
                except:
                    pass

        self.tree.tag_configure("success", background="#d4edda", foreground="#155724")
        self.tree.tag_configure("warning", background="#fff3cd", foreground="#856404")
        self.tree.tag_configure("error", background="#f8d7da", foreground="#721c24")

        stats = (f"Total: {total} | ✓ Exitosos: {exitosos} | "
                f"⚠ Con advertencias: {con_advertencias} | "
                f"⚠ Sin carpeta: {sin_carpeta} | ❌ Errores: {errores_extraccion + errores_io}")
        color = "green" if exitosos == total and con_advertencias == 0 else ("orange" if exitosos > 0 else "red")
        self.label_stats.config(text=stats, fg=color)
        self.label_progreso.config(text="✓ Proceso completado", fg="green")

        self.resultados = log_resultados

        mensaje = f"PROCESAMIENTO COMPLETADO\n\n"
        mensaje += f"📄 Total: {total}\n"
        mensaje += f"✅ Exitosos: {exitosos}\n"
        mensaje += f"⚠️  Con advertencias: {con_advertencias}\n"
        mensaje += f"⚠️  Sin carpeta: {sin_carpeta}\n"
        mensaje += f"❌ Errores: {errores_extraccion + errores_io}\n"
        
        if archivos_sin_carpeta:
            mensaje += f"\n📁 {len(archivos_sin_carpeta)} archivos sin carpeta en:\n{carpeta_sin_carpeta}"
        if archivos_con_error:
            mensaje += f"\n📁 {len(archivos_con_error)} archivos con error en:\n{carpeta_errores}"
        
        if exitosos == total and con_advertencias == 0:
            messagebox.showinfo("✓ Éxito Total", mensaje)
        elif exitosos > 0:
            messagebox.showwarning("⚠ Completado", mensaje)
        else:
            messagebox.showerror("❌ Error", mensaje)

        # Preguntar si desea crear carpetas faltantes
        if archivos_sin_carpeta:
            respuesta = messagebox.askyesno(
                "📁 Crear Carpetas",
                f"Se encontraron {len(archivos_sin_carpeta)} personas sin carpeta.\n\n"
                "¿Deseas crear las carpetas faltantes?\n\n"
                "Se crearán en la carpeta destino con el formato:\n"
                "N_CEDULA_NOMBRES_APELLIDOS\n\n"
                "Agrupadas de 100 en 100."
            )
            
            if respuesta:
                self.crear_carpetas_faltantes(archivos_sin_carpeta, carpeta_dest)


    def limpiar_resultados(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.label_stats.config(text="Esperando archivos...", fg="#6c757d")
        self.label_progreso.config(text="")
        self.progress['value'] = 0
        self.resultados = []
        self.tiempo_inicio = None
        self.tiempo_fin = None


    def exportar_log(self):
        """Exporta log ULTRA DETALLADO - VERSIÓN MODIFICADA"""
        if not self.resultados:
            messagebox.showinfo("Info", "No hay resultados para exportar.")
            return

        archivo = filedialog.asksaveasfilename(
            title="Guardar log detallado",
            defaultextension=".txt",
            filetypes=[("Archivo de texto", "*.txt")]
        )

        if not archivo:
            return

        try:
            exitosos = [r for r in self.resultados if r['prioridad'] == 1]
            con_advertencias = [r for r in exitosos if r.get('validacion', {}).get('advertencias', [])]
            sin_advertencias = [r for r in exitosos if not r.get('validacion', {}).get('advertencias', [])]
            sin_carpeta = [r for r in self.resultados if r['estado'] == 'SIN_CARPETA']
            errores = [r for r in self.resultados if r['prioridad'] == 4]
            
            por_cedula = [r for r in exitosos if r.get('metodo_busqueda') == 'CEDULA']
            por_nombre = [r for r in exitosos if r.get('metodo_busqueda') == 'NOMBRE']
            por_ambos = [r for r in exitosos if r.get('metodo_busqueda') == 'AMBOS']
            
            # Calcular tiempo de procesamiento
            tiempo_procesamiento = ""
            if self.tiempo_inicio and self.tiempo_fin:
                duracion = self.tiempo_fin - self.tiempo_inicio
                minutos = int(duracion // 60)
                segundos = int(duracion % 60)
                tiempo_procesamiento = f"{minutos}m {segundos}s"
            
            with open(archivo, "w", encoding="utf-8") as f:
                f.write("=" * 160 + "\n")
                f.write(" " * 40 + "LOG ULTRA DETALLADO - CLASIFICACIÓN DE CONTRATOS\n")
                f.write(" " * 50 + "SISTEMA BECAS UCE\n")
                f.write(f" " * 50 + f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 160 + "\n\n")

                f.write("╔" + "═" * 158 + "╗\n")
                f.write("║" + " " * 62 + "RESUMEN EJECUTIVO" + " " * 79 + "║\n")
                f.write("╠" + "═" * 158 + "╣\n")
                f.write(f"║  📊 Total procesados:            {len(self.resultados):<125}║\n")
                f.write(f"║  ✅ Distribuidos exitosamente:   {len(exitosos):<125}║\n")
                f.write(f"║     ├─ Sin advertencias:         {len(sin_advertencias):<125}║\n")
                f.write(f"║     └─ Con advertencias:         {len(con_advertencias):<125}║\n")
                f.write(f"║  ⚠️  Sin carpeta destino:        {len(sin_carpeta):<125}║\n")
                f.write(f"║  ❌ Errores totales:             {len(errores):<125}║\n")
                f.write("║" + " " * 158 + "║\n")
                f.write("║  🔍 MÉTODOS DE BÚSQUEDA UTILIZADOS:" + " " * 122 + "║\n")
                f.write(f"║     ├─ Por CÉDULA únicamente:    {len(por_cedula):<125}║\n")
                f.write(f"║     ├─ Por NOMBRE únicamente:    {len(por_nombre):<125}║\n")
                f.write(f"║     └─ Por AMBOS criterios:      {len(por_ambos):<125}║\n")
                
                tasa_exito = (len(exitosos) / len(self.resultados) * 100) if self.resultados else 0
                f.write("║" + " " * 158 + "║\n")
                f.write(f"║  📈 Tasa de éxito:               {tasa_exito:.1f}%{' ' * (121 - len(f'{tasa_exito:.1f}%'))}║\n")
                if tiempo_procesamiento:
                    f.write(f"║  ⏱️  Tiempo de procesamiento:    {tiempo_procesamiento}{' ' * (121 - len(tiempo_procesamiento))}║\n")
                f.write("╚" + "═" * 158 + "╝\n\n")

                # SECCIÓN 1: EXITOSOS SIN ADVERTENCIAS - SIMPLIFICADO
                if sin_advertencias:
                    f.write("\n" + "=" * 160 + "\n")
                    f.write(f"✅ ARCHIVOS DISTRIBUIDOS EXITOSAMENTE - SIN ADVERTENCIAS ({len(sin_advertencias)})\n")
                    f.write("=" * 160 + "\n")
                    f.write(f"✔️  {len(sin_advertencias)} archivos distribuidos correctamente sin advertencias\n")
                    f.write(f"✔️  Tiempo de extracción: {tiempo_procesamiento if tiempo_procesamiento else 'N/A'}\n")
                    f.write("✔️  Todos los archivos coincidieron por cédula y/o nombre\n\n")

                # SECCIÓN 2: EXITOSOS CON ADVERTENCIAS - MANTENER DETALLADO
                if con_advertencias:
                    f.write("\n" + "=" * 160 + "\n")
                    f.write(f"⚠️  ARCHIVOS DISTRIBUIDOS CON ADVERTENCIAS - REQUIEREN VERIFICACIÓN ({len(con_advertencias)})\n")
                    f.write("=" * 160 + "\n")
                    f.write("⚠️  Estos archivos se distribuyeron pero tienen discrepancias entre cédula/nombre\n")
                    f.write("=" * 160 + "\n\n")
                    
                    for idx, r in enumerate(con_advertencias, 1):
                        f.write(f"[{idx}] {'─' * 120}\n")
                        f.write(f"    📄 Archivo:               {r['archivo']} → P_{r['cedula']}.pdf\n")
                        f.write(f"    🆔 Cédula archivo:        {r['cedula']}\n")
                        f.write(f"    👤 Nombre extraído:       {r['nombre_completo']}\n")
                        f.write(f"    📆 Periodo:               {r['periodo'] or 'N/A'}\n")
                        f.write(f"    🏫 Facultad:              {r['facultad'] or 'N/A'}\n")
                        f.write(f"    🔍 Método de búsqueda:    {r['metodo_busqueda']}\n")
                        f.write(f"    📁 Carpeta destino:       {r['carpeta_destino']}\n")
                        f.write(f"    ✅ Estado:                {r['estado']}\n")
                        f.write("\n")
                        
                        advertencias = r.get('validacion', {}).get('advertencias', [])
                        if advertencias:
                            f.write(f"    🚨 ADVERTENCIAS DE VALIDACIÓN:\n")
                            for adv in advertencias:
                                for linea in adv.split('\n'):
                                    f.write(f"       {linea}\n")
                        
                        f.write("\n")

                # SECCIÓN 3: SIN CARPETA
                if sin_carpeta:
                    f.write("\n" + "=" * 160 + "\n")
                    f.write(f"⚠️  ARCHIVOS SIN CARPETA DESTINO ({len(sin_carpeta)})\n")
                    f.write("=" * 160 + "\n\n")
                    
                    for idx, r in enumerate(sin_carpeta, 1):
                        f.write(f"[{idx}] {r['archivo']}\n")
                        f.write(f"    🆔 Cédula:          {r['cedula']}\n")
                        f.write(f"    👤 Nombre:          {r['nombre_completo']}\n")
                        f.write(f"    📆 Periodo:         {r['periodo'] or 'N/A'}\n")
                        f.write(f"    🏫 Facultad:        {r['facultad'] or 'N/A'}\n\n")

                # SECCIÓN 4: ERRORES
                if errores:
                    f.write("\n" + "=" * 160 + "\n")
                    f.write(f"❌ ARCHIVOS CON ERRORES DE LECTURA ({len(errores)})\n")
                    f.write("=" * 160 + "\n\n")
                    
                    for idx, r in enumerate(errores, 1):
                        f.write(f"[{idx}] {r['archivo']}\n")
                        f.write(f"    🆔 Cédula:          {r['cedula']}\n")
                        f.write(f"    Estado:             {r['estado']}\n\n")

            messagebox.showinfo("✓ Exportado", f"Log guardado en:\n{archivo}")

        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar el log:\n{str(e)}")


if __name__ == "__main__":
    root = tk.Tk()
    app = ClasificadorContratosApp(root)
    root.mainloop()
