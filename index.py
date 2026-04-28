# Importaciones
import csv
import html
from collections import Counter, defaultdict
from pathlib import Path

DATA_FILE = Path("data") / "MEN_ESTADISTICAS_EN_EDUCACION_EN_PREESCOLAR,_BÁSICA_Y_MEDIA_POR_DEPARTAMENTO_20260428.csv"
REPORT_FILE = Path("reporte.html")


def try_open_csv(path, encodings=("utf-8-sig", "latin-1")):
    for enc in encodings:
        try:
            return open(path, newline="", encoding=enc), enc
        except UnicodeDecodeError:
            continue
    raise ValueError(f"No se pudo abrir el archivo {path} con las codificaciones probadas.")


def parse_number(value):
    if value is None:
        return None
    value = value.strip()
    if value == "":
        return None
    value = value.replace("%", "")
    value = value.replace(".0", "")
    value = value.replace(".", "").replace(",", ".")
    try:
        return float(value)
    except ValueError:
        return None


def read_dataset(path):
    with try_open_csv(path)[0] as f:
        reader = csv.reader(f)
        rows = [row for row in reader if row]

    if not rows:
        raise ValueError("El archivo está vacío o no contiene filas legibles.")

    headers = rows[0]
    data = [dict(zip(headers, row)) for row in rows[1:]]
    return headers, data


def profile_columns(data, headers):
    profiles = {}
    total_rows = len(data)

    for header in headers:
        counter = Counter()
        numeric_values = []
        missing = 0

        for row in data:
            raw_value = row.get(header, "")
            value = raw_value.strip()
            if value == "":
                missing += 1
                continue

            counter[value] += 1
            numeric = parse_number(value)
            if numeric is not None:
                numeric_values.append(numeric)

        non_missing = total_rows - missing
        unique_count = len(counter)
        most_common = counter.most_common(5)

        if non_missing == 0:
            inferred_type = "empty"
        elif numeric_values and len(numeric_values) == non_missing:
            inferred_type = "numeric"
        elif numeric_values:
            inferred_type = "mixed"
        else:
            inferred_type = "text"

        numeric_summary = None
        if numeric_values:
            sorted_values = sorted(numeric_values)
            count = len(numeric_values)
            numeric_summary = {
                "count": count,
                "missing_as_numeric": non_missing - count,
                "min": min(numeric_values),
                "max": max(numeric_values),
                "mean": sum(numeric_values) / count,
                "median": sorted_values[count // 2],
            }

        profiles[header] = {
            "type": inferred_type,
            "missing": missing,
            "non_missing": non_missing,
            "unique": unique_count,
            "top": most_common,
            "numeric": numeric_summary,
        }

    return profiles


def print_profiling_report(headers, data, profiles):
    total_rows = len(data)
    print("Archivo:", DATA_FILE)
    print("Filas totales:", total_rows)
    print("Columnas:", len(headers))
    print("\nColumnas y resumen de perfilado:")

    for header in headers:
        profile = profiles[header]
        print(f"\n- {header}")
        print(f"  Tipo inferido: {profile['type']}")
        print(f"  Valores no nulos: {profile['non_missing']}")
        print(f"  Valores nulos: {profile['missing']}")
        print(f"  Valores únicos: {profile['unique']}")
        print("  Top valores:")
        for value, count in profile['top']:
            print(f"    {value}: {count}")
        if profile['numeric'] is not None:
            numeric = profile['numeric']
            print("  Estadísticas numéricas:")
            print(f"    Min: {numeric['min']:.2f}")
            print(f"    Máx: {numeric['max']:.2f}")
            print(f"    Media: {numeric['mean']:.2f}")
            print(f"    Mediana: {numeric['median']:.2f}")
            if numeric['missing_as_numeric'] > 0:
                print(f"    Valores no numéricos dentro de filas no nulas: {numeric['missing_as_numeric']}")


def save_report_html(headers, data, profiles, output_path):
    total_rows = len(data)
    rows = []
    rows.append("<html><head><meta charset='UTF-8'><title>Reporte de Perfilado</title>")
    rows.append("<style>body{font-family:Arial,sans-serif;margin:24px;}table{border-collapse:collapse;width:100%;margin-bottom:24px;}th,td{border:1px solid #ccc;padding:8px;text-align:left;}th{background:#f0f0f0;}h1,h2{color:#333;}</style>")
    rows.append("</head><body>")
    rows.append("<h1>Reporte de Perfilado del Dataset</h1>")
    rows.append(f"<p><strong>Archivo:</strong> {html.escape(str(DATA_FILE))}</p>")
    rows.append(f"<p><strong>Filas totales:</strong> {total_rows}</p>")
    rows.append(f"<p><strong>Columnas:</strong> {len(headers)}</p>")
    rows.append("<h2>Resumen por columna</h2>")

    for header in headers:
        profile = profiles[header]
        rows.append(f"<h3>{html.escape(header)}</h3>")
        rows.append("<table>")
        rows.append("<tr><th>Propiedad</th><th>Valor</th></tr>")
        rows.append(f"<tr><td>Tipo inferido</td><td>{html.escape(profile['type'])}</td></tr>")
        rows.append(f"<tr><td>Valores no nulos</td><td>{profile['non_missing']}</td></tr>")
        rows.append(f"<tr><td>Valores nulos</td><td>{profile['missing']}</td></tr>")
        rows.append(f"<tr><td>Valores únicos</td><td>{profile['unique']}</td></tr>")
        rows.append("</table>")

        rows.append("<table>")
        rows.append("<tr><th>Top valores</th><th>Cuenta</th></tr>")
        for value, count in profile['top']:
            rows.append(f"<tr><td>{html.escape(value)}</td><td>{count}</td></tr>")
        rows.append("</table>")

        if profile['numeric'] is not None:
            numeric = profile['numeric']
            rows.append("<table>")
            rows.append("<tr><th>Estadístico</th><th>Valor</th></tr>")
            rows.append(f"<tr><td>Min</td><td>{numeric['min']:.2f}</td></tr>")
            rows.append(f"<tr><td>Máx</td><td>{numeric['max']:.2f}</td></tr>")
            rows.append(f"<tr><td>Media</td><td>{numeric['mean']:.2f}</td></tr>")
            rows.append(f"<tr><td>Mediana</td><td>{numeric['median']:.2f}</td></tr>")
            if numeric['missing_as_numeric'] > 0:
                rows.append(f"<tr><td>Valores no numéricos dentro de filas no nulas</td><td>{numeric['missing_as_numeric']}</td></tr>")
            rows.append("</table>")

    rows.append("</body></html>")

    output_path.write_text("\n".join(rows), encoding="utf-8")


def main():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"No se encontró el archivo de datos: {DATA_FILE}")

    headers, data = read_dataset(DATA_FILE)
    profiles = profile_columns(data, headers)

    save_report_html(headers, data, profiles, REPORT_FILE)
    print(f"Reporte guardado en: {REPORT_FILE}")


if __name__ == "__main__":
    main()

