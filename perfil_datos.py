"""
Perfil de ESTRUCTURA de los datos del reto (corre 100 % en local).

Uso:   python perfil_datos.py data/            (genera perfil_datos.md)

Qué incluye: por archivo, filas, columnas, tipo, % de vacíos, número de valores distintos,
mínimo/máximo de fechas y rangos (percentiles) de columnas numéricas.
Qué NO incluye: ninguna fila, ningún identificador ni valores individuales.
Las categorías (por ejemplo, estado o tipo) solo se listan si tienen 15 valores o menos
y la columna no parece un identificador.

Revise el .md antes de compartirlo con cualquier persona o servicio externo (T&C, sección 13).
"""
import csv
import re
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
CHUNK = 500_000
ISO = re.compile(r"^\s*\d{4}-\d{1,2}-\d{1,2}")


def a_fecha(s):
    # ISO (AAAA-MM-DD) se lee tal cual; otros formatos (DD/MM/AAAA) con el día primero
    s = s.astype(str)
    iso = s.str.match(ISO)
    out = pd.to_datetime(s.where(iso), errors="coerce", format="mixed")
    resto = ~iso
    if resto.any():
        out[resto] = pd.to_datetime(s[resto], errors="coerce", dayfirst=True, format="mixed")
    return out
MAX_CATS = 15
PATRON_ID = re.compile(r"(^id$|^id_|_id$|^cod_?cliente|cuenta|contrato|^nic$|^niu$|medidor|serial|cedula|documento|nombre|direcci|telefono|correo|email|placa)", re.I)


def detectar_formato(ruta):
    for enc in ("utf-8-sig", "latin-1"):
        try:
            with open(ruta, encoding=enc) as fh:
                muestra = fh.read(65536)
            sep = csv.Sniffer().sniff(muestra, delimiters=",;|\t").delimiter
            return enc, sep
        except (UnicodeDecodeError, csv.Error):
            continue
    return "latin-1", ","


def leer_trozos(ruta):
    if ruta.suffix.lower() in (".xlsx", ".xls"):
        yield pd.read_excel(ruta)
    elif ruta.suffix.lower() == ".parquet":
        yield pd.read_parquet(ruta)
    else:
        enc, sep = detectar_formato(ruta)
        yield from pd.read_csv(ruta, sep=sep, encoding=enc, chunksize=CHUNK, low_memory=False)


def perfilar(ruta):
    filas, nulos, distintos, num_muestras, fechas, tipos = 0, {}, {}, {}, {}, {}
    cols_fecha = None
    for df in leer_trozos(ruta):
        if cols_fecha is None:
            cols_fecha = []
            for c in df.columns:
                if pd.api.types.is_object_dtype(df[c]) or pd.api.types.is_string_dtype(df[c]):
                    m = df[c].dropna().astype(str).head(200)
                    if len(m) and a_fecha(m).notna().mean() > .9 and not m.str.fullmatch(r"-?\d+(\.\d+)?").all():
                        cols_fecha.append(c)
        filas += len(df)
        for c in df.columns:
            s = df[c]
            nulos[c] = nulos.get(c, 0) + int(s.isna().sum())
            tipos.setdefault(c, str(s.dtype))
            if c in cols_fecha:
                f = a_fecha(s)
                lo, hi = f.min(), f.max()
                a, b = fechas.get(c, (lo, hi))
                fechas[c] = (min(a, lo) if pd.notna(a) else lo, max(b, hi) if pd.notna(b) else hi)
                tipos[c] = "fecha"
            elif pd.api.types.is_numeric_dtype(s) and not PATRON_ID.search(str(c)):
                v = s.dropna().to_numpy()
                if len(v):
                    num_muestras.setdefault(c, []).append(np.random.default_rng(0).choice(v, min(len(v), 20000), replace=False))
            d = distintos.setdefault(c, set())
            if len(d) <= 5000:
                d.update(s.dropna().astype(str).unique()[:5000])

    lineas = [f"## {ruta.name}", "", f"- Filas: {filas:,}", f"- Columnas: {len(tipos)}", "",
              "| Columna | Tipo | % vacíos | Distintos | Rango / categorías |", "| --- | --- | --- | --- | --- |"]
    for c in tipos:
        nd = len(distintos[c])
        nd_txt = f"{nd:,}" if nd <= 5000 else "> 5.000"
        rango = ""
        if c in fechas:
            rango = f"{fechas[c][0]} → {fechas[c][1]}"
        elif c in num_muestras:
            v = np.concatenate(num_muestras[c])
            p = np.percentile(v, [1, 50, 99])
            rango = f"p1 {p[0]:.4g} · mediana {p[1]:.4g} · p99 {p[2]:.4g} · negativos {100 * (v < 0).mean():.1f} %"
        elif nd <= MAX_CATS and not PATRON_ID.search(str(c)):
            rango = "categorías: " + ", ".join(sorted(distintos[c]))
        elif PATRON_ID.search(str(c)):
            rango = "(posible identificador: valores omitidos)"
        lineas.append(f"| {c} | {tipos[c]} | {100 * nulos[c] / max(filas, 1):.1f} | {nd_txt} | {rango} |")
    return "\n".join(lineas) + "\n"


if __name__ == "__main__":
    carpeta = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
    archivos = sorted(p for p in carpeta.rglob("*") if p.suffix.lower() in (".csv", ".txt", ".xlsx", ".xls", ".parquet"))
    if not archivos:
        sys.exit(f"No encontré archivos de datos en {carpeta.resolve()}")
    partes = ["# Perfil de estructura de los datos (sin filas ni identificadores)", ""]
    for a in archivos:
        print("Perfilando", a.name, "...")
        try:
            partes.append(perfilar(a))
        except Exception as e:
            partes.append(f"## {a.name}\n\nNo se pudo leer: {e}\n")
    Path("perfil_datos.md").write_text("\n".join(partes), encoding="utf-8")
    print("Listo: perfil_datos.md (revíselo antes de compartirlo)")
