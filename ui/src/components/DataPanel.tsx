import { api } from "../api";
import type { DatasetsResponse, CsvPreview } from "../types";

export function DataPanel({
  data,
  onPreview,
}: {
  data: DatasetsResponse;
  onPreview: (bucket: string, filename: string) => void;
}) {
  return (
    <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))" }}>
      {Object.entries(data.buckets).map(([bucket, files]) => (
        <div className="stat" key={bucket}>
          <div className="k">{bucket}</div>
          <div className="v">{files.length}</div>
          <div className="s">files</div>
          <ul className="plain small" style={{ marginTop: 8, color: "var(--muted)", lineHeight: 1.8 }}>
            {files.length === 0 ? (
              <li>empty</li>
            ) : (
              files.map((f) => (
                <li key={f.filename}>
                  <strong style={{ color: "var(--text)" }}>{f.filename}</strong>
                  <div style={{ fontSize: ".72rem" }}>{f.rows} rows · {Math.round(f.bytes / 1024)} KB</div>
                  <div style={{ fontSize: ".72rem" }}>
                    <a href={api.downloadUrl(bucket, f.filename)} target="_blank" rel="noreferrer">download</a>
                    {" · "}
                    <a href="#" onClick={(e) => { e.preventDefault(); onPreview(bucket, f.filename); }}>preview</a>
                  </div>
                </li>
              ))
            )}
          </ul>
        </div>
      ))}
    </div>
  );
}

export function PreviewTable({ preview }: { preview: CsvPreview | null }) {
  if (!preview) return null;
  const cols = preview.columns.slice(0, 8);
  return (
    <div>
      <div className="row" style={{ marginBottom: 8 }}>
        <strong>{preview.bucket}/{preview.filename}</strong>
        <span className="muted small">{preview.rows_returned} of up to 50 rows · {preview.columns.length} columns</span>
      </div>
      <div className="scroll">
        <table>
          <thead><tr>{cols.map((c) => (<th key={c}>{c}</th>))}</tr></thead>
          <tbody>
            {preview.rows.map((r, i) => (
              <tr key={i}>{cols.map((c) => (<td key={c}>{r[c]}</td>))}</tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
