# -*- coding: utf-8 -*-
"""CaptionAI: captions and hashtags for your photos.

One window: open a photo, choose the engine, the language and the tone, and
press «Write captions». The engine (folder «captionai») does the work.
"""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageOps, ImageTk

try:  # HEIC and HEIF photos of an iPhone
    from pillow_heif import register_heif_opener

    register_heif_opener()
except Exception:  # noqa: BLE001 - the app works with JPG and PNG
    pass

from captionai import service as motor
from captionai.ai.api_check import check_api
from captionai.config import (
    DEFAULT_API_BASE,
    DEFAULT_API_MODEL,
    load_settings,
    save_settings,
)
from captionai.local_ai import MODEL_NAME, local_ai
from captionai.storage import HistoryStore

APP = "CaptionAI"
VERSION = "1.0"

FONDO = "#07070f"
TARJETA = "#0d1330"
TARJETA_ALT = "#131a3d"
BORDE = "#1d2752"
TEXTO = "#eef1ff"
TEXTO_SUAVE = "#8b93c4"
ACENTO = "#ff2e88"
CIAN = "#2ee6ff"
EXITO = "#39d98a"
ERROR = "#ff5d7a"
FUENTE = "Segoe UI"

MOTORES = {"Auto": "auto", "Local AI": "local", "Demo": "demo", "API": "api"}
IDIOMAS = {"English": "en", "Spanish": "es", "Swedish": "sv"}
TONOS = {
    "Artistic": "artistic",
    "Professional": "professional",
    "Emotional": "emotional",
    "Documentary": "documentary",
    "Funny": "funny",
}
FOTOS = [
    ("Photos", "*.jpg *.jpeg *.png *.webp *.heic *.heif"),
    ("All the files", "*.*"),
]


def etiqueta_de(mapa: dict, valor: str, reserva: str) -> str:
    """The label of a stored code, or the fallback."""
    for etiqueta, codigo in mapa.items():
        if codigo == valor:
            return etiqueta
    return reserva


def entero(valor, reserva: int, minimo: int, maximo: int) -> int:
    """A text as a number, inside the limits."""
    try:
        return max(minimo, min(maximo, int(valor)))
    except (TypeError, ValueError):
        return reserva


def con_almohadilla(etiquetas) -> str:
    """Put # in front of each hashtag."""
    return " ".join("#" + str(t).strip().lstrip("#") for t in etiquetas if str(t).strip())


class Ventana:
    """The window of CaptionAI."""

    def __init__(self, raiz: tk.Tk) -> None:
        self.raiz = raiz
        self.ajustes = load_settings()
        self.servicio = motor.CaptionService(self.ajustes, HistoryStore())
        self.foto: Path | None = None
        self._imagen_tk = None
        self._cola = queue.Queue()
        self._cola_local = queue.Queue()
        self._cola_api = queue.Queue()
        self._construir()
        self._revisar_estado_local()

    # ---------------------------------------------------------------- vista
    def _construir(self) -> None:
        self.raiz.title(f"{APP} {VERSION}")
        self.raiz.configure(bg=FONDO)
        self.raiz.geometry("1040x760")
        self.raiz.minsize(940, 700)

        cabecera = tk.Frame(self.raiz, bg=FONDO)
        cabecera.pack(fill="x", padx=22, pady=(18, 8))
        tk.Label(
            cabecera, text=APP, bg=FONDO, fg=TEXTO, font=(FUENTE, 24, "bold")
        ).pack(side="left")
        tk.Label(
            cabecera, text=f" {VERSION}", bg=FONDO, fg=ACENTO,
            font=(FUENTE, 11, "bold"),
        ).pack(side="left", pady=(8, 0))
        tk.Label(
            cabecera, text="Captions and hashtags for your photos.",
            bg=FONDO, fg=TEXTO_SUAVE, font=(FUENTE, 10),
        ).pack(side="left", padx=(16, 0), pady=(8, 0))

        cuerpo = tk.Frame(self.raiz, bg=FONDO)
        cuerpo.pack(fill="both", expand=True, padx=22, pady=(6, 18))
        cuerpo.columnconfigure(0, weight=0)
        cuerpo.columnconfigure(1, weight=1)
        cuerpo.rowconfigure(0, weight=1)

        self._columna_foto(cuerpo)
        self._columna_textos(cuerpo)

    def _columna_foto(self, padre: tk.Frame) -> None:
        tarjeta = self._tarjeta(padre, "PHOTO")
        tarjeta.master.grid(row=0, column=0, sticky="nsew", padx=(0, 14))

        self.lienzo = tk.Label(
            tarjeta, bg="#0a0e22", fg=TEXTO_SUAVE, font=(FUENTE, 10),
            text="Open a photo", width=40, height=16, bd=0,
        )
        self.lienzo.pack(fill="both", expand=True, pady=(4, 10))

        tk.Button(
            tarjeta, text="Open photo", command=self._abrir_foto,
            bg=ACENTO, fg="#ffffff", activebackground="#ff5da2",
            activeforeground="#ffffff", relief="flat", bd=0,
            font=(FUENTE, 10, "bold"), padx=16, pady=8, cursor="hand2",
        ).pack(fill="x")

        self.etiqueta_foto = tk.Label(
            tarjeta, text="No photo yet.", bg=TARJETA, fg=TEXTO_SUAVE,
            font=(FUENTE, 9), anchor="w", justify="left", wraplength=380,
        )
        self.etiqueta_foto.pack(fill="x", pady=(10, 0))

    def _columna_textos(self, padre: tk.Frame) -> None:
        tarjeta = self._tarjeta(padre, "CAPTIONS")
        tarjeta.master.grid(row=0, column=1, sticky="nsew")

        controles = tk.Frame(tarjeta, bg=TARJETA)
        controles.pack(fill="x", pady=(4, 0))

        self.var_motor = tk.StringVar(
            value=etiqueta_de(MOTORES, self.ajustes.engine, "Auto")
        )
        self.var_idioma = tk.StringVar(
            value=etiqueta_de(IDIOMAS, self.ajustes.language, "English")
        )
        self.var_tono = tk.StringVar(
            value=etiqueta_de(TONOS, self.ajustes.tone, "Artistic")
        )
        self.var_cantidad = tk.StringVar(value=str(self.ajustes.caption_count))
        self.var_etiquetas = tk.StringVar(value=str(self.ajustes.hashtag_count))

        for columna, texto, variable, valores, ancho in (
            (0, "Engine", self.var_motor, list(MOTORES), 12),
            (2, "Text in", self.var_idioma, list(IDIOMAS), 10),
            (4, "Tone", self.var_tono, list(TONOS), 12),
        ):
            self._rotulo(controles, texto).grid(
                row=0, column=columna, sticky="w", padx=(0, 6)
            )
            ttk.Combobox(
                controles, textvariable=variable, state="readonly",
                values=valores, width=ancho,
            ).grid(row=0, column=columna + 1, padx=(0, 18), sticky="w")

        self._rotulo(controles, "Captions").grid(row=1, column=0, sticky="w",
                                                pady=(10, 0), padx=(0, 6))
        ttk.Spinbox(
            controles, from_=1, to=5, width=4, textvariable=self.var_cantidad
        ).grid(row=1, column=1, sticky="w", pady=(10, 0), padx=(0, 18))
        self._rotulo(controles, "Hashtags").grid(row=1, column=2, sticky="w",
                                                pady=(10, 0), padx=(0, 6))
        ttk.Spinbox(
            controles, from_=5, to=30, width=4, textvariable=self.var_etiquetas
        ).grid(row=1, column=3, sticky="w", pady=(10, 0), padx=(0, 18))

        fila = tk.Frame(tarjeta, bg=TARJETA)
        fila.pack(fill="x", pady=(14, 0))
        self.boton_escribir = tk.Button(
            fila, text="Write captions", command=self.escribir,
            bg=ACENTO, fg="#ffffff", activebackground="#ff5da2",
            activeforeground="#ffffff", relief="flat", bd=0,
            font=(FUENTE, 10, "bold"), padx=16, pady=8, cursor="hand2",
        )
        self.boton_escribir.pack(side="left")
        self.boton_copiar = tk.Button(
            fila, text="Copy caption", command=lambda: self.copiar(False),
            state="disabled", relief="flat", bd=0, font=(FUENTE, 10),
            padx=14, pady=8, bg=TARJETA_ALT, fg=TEXTO,
            activebackground=BORDE, activeforeground=TEXTO, cursor="hand2",
        )
        self.boton_copiar.pack(side="left", padx=(10, 0))
        self.boton_todo = tk.Button(
            fila, text="Copy caption + hashtags", command=lambda: self.copiar(True),
            state="disabled", relief="flat", bd=0, font=(FUENTE, 10),
            padx=14, pady=8, bg=TARJETA_ALT, fg=TEXTO,
            activebackground=BORDE, activeforeground=TEXTO, cursor="hand2",
        )
        self.boton_todo.pack(side="left", padx=(10, 0))

        self.estado = tk.Label(
            tarjeta, text="Open a photo and press «Write captions».",
            bg=TARJETA, fg=TEXTO_SUAVE, font=(FUENTE, 9), anchor="w",
            justify="left", wraplength=560,
        )
        self.estado.pack(fill="x", pady=(10, 0))

        caja = tk.Frame(tarjeta, bg=TARJETA)
        caja.pack(fill="both", expand=True, pady=(10, 0))
        self.lista = tk.Listbox(
            caja, height=5, activestyle="none", bg=TARJETA_ALT, fg=TEXTO,
            selectbackground=ACENTO, selectforeground="#ffffff",
            highlightthickness=1, highlightbackground=BORDE, bd=0,
            font=(FUENTE, 10), exportselection=False,
        )
        self.lista.pack(side="left", fill="both", expand=True)
        barra = ttk.Scrollbar(caja, orient="vertical", command=self.lista.yview)
        barra.pack(side="right", fill="y")
        self.lista.configure(yscrollcommand=barra.set)

        self._rotulo(tarjeta, "Hashtags").pack(anchor="w", pady=(10, 4))
        self.caja_tags = tk.Text(
            tarjeta, height=3, wrap="word", bg=TARJETA_ALT, fg=TEXTO,
            insertbackground=TEXTO, relief="flat", bd=0, font=(FUENTE, 9),
            padx=8, pady=6, highlightthickness=1, highlightbackground=BORDE,
            highlightcolor=ACENTO,
        )
        self.caja_tags.pack(fill="x")

        fila_local = tk.Frame(tarjeta, bg=TARJETA)
        fila_local.pack(fill="x", pady=(10, 0))
        self.etiqueta_local = tk.Label(
            fila_local, text="", bg=TARJETA, fg=TEXTO_SUAVE, font=(FUENTE, 8),
            anchor="w", justify="left", wraplength=430,
        )
        self.etiqueta_local.pack(side="left", fill="x", expand=True)
        self.boton_local = tk.Button(
            fila_local, text="Download local AI", command=self.descargar_local,
            relief="flat", bd=0, font=(FUENTE, 9), padx=12, pady=6,
            bg=TARJETA_ALT, fg=TEXTO, activebackground=BORDE,
            activeforeground=TEXTO, cursor="hand2",
        )
        self.boton_local.pack(side="right")

        self._tarjeta_api(tarjeta)

    def _tarjeta_api(self, padre: tk.Frame) -> None:
        caja = tk.Frame(padre, bg=TARJETA_ALT, padx=12, pady=10)
        caja.pack(fill="x", pady=(12, 0))
        caja.columnconfigure(1, weight=1)

        self._rotulo(caja, "API key", TARJETA_ALT).grid(row=0, column=0, sticky="w")
        self.entrada_clave = ttk.Entry(caja, show="\u2022")
        self.entrada_clave.grid(row=0, column=1, sticky="ew", padx=(8, 12))
        if self.ajustes.resolved_key():
            self.entrada_clave.insert(0, self.ajustes.resolved_key())
        tk.Button(
            caja, text="Test the API", command=self.probar_api, relief="flat",
            bd=0, font=(FUENTE, 9), padx=12, pady=6, bg=TARJETA, fg=TEXTO,
            activebackground=BORDE, activeforeground=TEXTO, cursor="hand2",
        ).grid(row=0, column=2, sticky="e")

        self._rotulo(caja, "Address", TARJETA_ALT).grid(
            row=1, column=0, sticky="w", pady=(8, 0)
        )
        self.entrada_base = ttk.Entry(caja)
        self.entrada_base.grid(row=1, column=1, columnspan=2, sticky="ew",
                              padx=(8, 0), pady=(8, 0))
        self.entrada_base.insert(0, self.ajustes.api_base_url or DEFAULT_API_BASE)

        self._rotulo(caja, "Model", TARJETA_ALT).grid(
            row=2, column=0, sticky="w", pady=(8, 0)
        )
        self.entrada_modelo = ttk.Entry(caja)
        self.entrada_modelo.grid(row=2, column=1, columnspan=2, sticky="ew",
                                padx=(8, 0), pady=(8, 0))
        self.entrada_modelo.insert(0, self.ajustes.api_model or DEFAULT_API_MODEL)

        self.etiqueta_api = tk.Label(
            caja, text="Any OpenAI-compatible address. The key stays on this PC.",
            bg=TARJETA_ALT, fg=TEXTO_SUAVE, font=(FUENTE, 8), anchor="w",
            justify="left", wraplength=520,
        )
        self.etiqueta_api.grid(row=3, column=0, columnspan=3, sticky="ew",
                              pady=(8, 0))

    def _tarjeta(self, padre: tk.Frame, titulo: str) -> tk.Frame:
        borde = tk.Frame(padre, bg=TARJETA, highlightthickness=1,
                         highlightbackground=BORDE)
        interior = tk.Frame(borde, bg=TARJETA, padx=16, pady=14)
        interior.pack(fill="both", expand=True)
        tk.Label(
            interior, text=titulo, bg=TARJETA, fg=CIAN,
            font=(FUENTE, 9, "bold"), anchor="w",
        ).pack(fill="x", pady=(0, 8))
        return interior

    def _rotulo(self, padre: tk.Frame, texto: str,
                fondo: str = TARJETA) -> tk.Label:
        return tk.Label(padre, text=texto, bg=fondo, fg=TEXTO_SUAVE,
                        font=(FUENTE, 9))

    # ---------------------------------------------------------------- foto
    def _abrir_foto(self) -> None:
        elegida = filedialog.askopenfilename(
            parent=self.raiz, title="Open a photo", filetypes=FOTOS
        )
        if not elegida:
            return
        ruta = Path(elegida)
        try:
            self._mostrar(ruta)
        except Exception as error:  # noqa: BLE001 - any broken file
            messagebox.showerror(APP, f"The photo could not be opened: {error}",
                                 parent=self.raiz)
            return
        self.foto = ruta
        self.etiqueta_foto.configure(text=str(ruta))
        self.estado.configure(text="Press «Write captions».", fg=TEXTO_SUAVE)

    def _mostrar(self, ruta: Path) -> None:
        imagen = ImageOps.exif_transpose(Image.open(ruta)).convert("RGB")
        imagen.thumbnail((380, 380), Image.LANCZOS)
        self._imagen_tk = ImageTk.PhotoImage(imagen)
        self.lienzo.configure(image=self._imagen_tk, text="", width=0, height=0)

    # ------------------------------------------------------------- ajustes
    def _leer_ajustes(self):
        self.ajustes.engine = MOTORES.get(self.var_motor.get(), "auto")
        self.ajustes.language = IDIOMAS.get(self.var_idioma.get(), "en")
        self.ajustes.tone = TONOS.get(self.var_tono.get(), "artistic")
        self.ajustes.caption_count = entero(self.var_cantidad.get(), 1, 1, 5)
        self.ajustes.hashtag_count = entero(self.var_etiquetas.get(), 12, 5, 30)
        self.ajustes.api_key = self.entrada_clave.get().strip()
        self.ajustes.api_base_url = (
            self.entrada_base.get().strip() or DEFAULT_API_BASE
        )
        self.ajustes.api_model = self.entrada_modelo.get().strip() or DEFAULT_API_MODEL
        self.ajustes.use_api = self.ajustes.engine != "demo"
        return self.ajustes

    # -------------------------------------------------------------- textos
    def escribir(self) -> None:
        if self.foto is None:
            messagebox.showinfo(APP, "Open a photo first.", parent=self.raiz)
            return
        ajustes = self._leer_ajustes()
        save_settings(ajustes)
        self.servicio.update_settings(ajustes)

        self.boton_escribir.configure(state="disabled")
        self.estado.configure(
            text="Writing. The local AI takes a few seconds.", fg=TEXTO_SUAVE
        )
        self.raiz.configure(cursor="watch")

        def trabajo() -> None:
            try:
                self._cola.put(("texto", self.servicio.generate(self.foto, save=True)))
            except Exception as error:  # noqa: BLE001 - it goes to the window
                self._cola.put(("error", error))

        threading.Thread(target=trabajo, daemon=True).start()
        self._revisar_texto()

    def _revisar_texto(self) -> None:
        try:
            tipo, dato = self._cola.get_nowait()
        except queue.Empty:
            self.raiz.after(150, self._revisar_texto)
            return
        self.raiz.configure(cursor="")
        self.boton_escribir.configure(state="normal")
        if tipo == "error":
            self.estado.configure(text=f"Could not write the captions: {dato}",
                                  fg=ERROR)
            return
        self.lista.delete(0, "end")
        for texto in dato.captions:
            self.lista.insert("end", texto)
        if dato.captions:
            self.lista.selection_set(0)
            self.boton_copiar.configure(state="normal")
            self.boton_todo.configure(state="normal")
        self.caja_tags.delete("1.0", "end")
        self.caja_tags.insert("1.0", con_almohadilla(dato.hashtags))
        partes = [f"Engine: {dato.engine}"]
        if dato.note:
            partes.append(dato.note)
        if dato.warning:
            partes.append(dato.warning)
        self.estado.configure(text="  ·  ".join(partes), fg=TEXTO_SUAVE)

    def copiar(self, con_etiquetas: bool) -> None:
        elegida = self.lista.curselection()
        if not elegida:
            messagebox.showinfo(APP, "Choose a caption in the list first.",
                                parent=self.raiz)
            return
        texto = self.lista.get(elegida[0]).strip()
        etiquetas = self.caja_tags.get("1.0", "end").strip()
        if con_etiquetas and etiquetas:
            texto = f"{texto}\n\n{etiquetas}"
        self.raiz.clipboard_clear()
        self.raiz.clipboard_append(texto)
        self.estado.configure(text="The text is in the clipboard.", fg=EXITO)

    # ------------------------------------------------------------ local AI
    def _revisar_estado_local(self) -> None:
        situacion = local_ai.status()
        if not situacion.server:
            self.etiqueta_local.configure(
                text="Local AI: the server is not in this copy. Use Demo or API."
            )
            self.boton_local.configure(state="disabled")
        elif situacion.ready:
            self.etiqueta_local.configure(
                text=f"Local AI: ready ({MODEL_NAME}) on this PC."
            )
            self.boton_local.configure(state="disabled")
        else:
            self.etiqueta_local.configure(
                text="Local AI: the model is not installed. It works with no "
                "key and no network after the download."
            )
            self.boton_local.configure(state="normal")

    def descargar_local(self) -> None:
        self.boton_local.configure(state="disabled")
        self.etiqueta_local.configure(
            text="Downloading the local AI. Keep the app open."
        )
        idioma = self._leer_ajustes().language

        def progreso(nombre: str, hecho: int, total: int) -> None:
            self._cola_local.put(("progreso", nombre, hecho, total))

        def trabajo() -> None:
            try:
                local_ai.download(progreso, None, idioma)
                self._cola_local.put(("fin", ""))
            except Exception as error:  # noqa: BLE001 - it goes to the window
                self._cola_local.put(("fallo", error))

        threading.Thread(target=trabajo, daemon=True).start()
        self._revisar_local()

    def _revisar_local(self) -> None:
        try:
            dato = self._cola_local.get_nowait()
        except queue.Empty:
            self.raiz.after(150, self._revisar_local)
            return
        if dato[0] == "progreso":
            _, nombre, hecho, total = dato
            porciento = 0 if not total else int(hecho * 100 / total)
            self.etiqueta_local.configure(text=f"Downloading {nombre}: {porciento}%")
            self.raiz.after(100, self._revisar_local)
            return
        if dato[0] == "fin":
            self._revisar_estado_local()
            self.estado.configure(text="The local AI is ready.", fg=EXITO)
            return
        self.etiqueta_local.configure(
            text=f"Could not download the local AI: {dato[1]}"
        )
        self.boton_local.configure(state="normal")

    # ----------------------------------------------------------------- api
    def probar_api(self) -> None:
        ajustes = self._leer_ajustes()
        save_settings(ajustes)
        self.etiqueta_api.configure(text="Testing the API…", fg=TEXTO_SUAVE)

        def trabajo() -> None:
            bien, texto = check_api(
                ajustes.api_base_url, ajustes.resolved_key(),
                ajustes.api_model, ajustes.language,
            )
            self._cola_api.put((bien, texto))

        threading.Thread(target=trabajo, daemon=True).start()
        self._revisar_api()

    def _revisar_api(self) -> None:
        try:
            bien, texto = self._cola_api.get_nowait()
        except queue.Empty:
            self.raiz.after(150, self._revisar_api)
            return
        self.etiqueta_api.configure(text=texto, fg=EXITO if bien else ERROR)


def main() -> None:
    raiz = tk.Tk()
    Ventana(raiz)
    raiz.mainloop()


if __name__ == "__main__":
    main()
