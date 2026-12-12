import { useEffect, useRef, useState } from "react";
import type { components } from "../../../api/schema";
import { analysisCategories, formatAnalysisCategory } from "../../../presentation";
import { addItem } from "../../../review/draft";
import { Button } from "../../ui/Button/Button";
import { Card } from "../../ui/Card/Card";
import { Icon } from "../../ui/Icon/Icon";
import styles from "../editor.module.css";

type Analysis = components["schemas"]["Analysis"];
type AnalysisCategory = components["schemas"]["AnalysisCategory"];

interface AnalysisEditorProps {
  analysis: Analysis;
  onChange: (analysis: Analysis) => void;
}

/** Edits the summary and the items of the pedagogical review: content, category, new and deleted items. */
export function AnalysisEditor({ analysis, onChange }: AnalysisEditorProps) {
  const fields = useRef(new Map<string, HTMLTextAreaElement>());
  const addButton = useRef<HTMLButtonElement>(null);
  // Where the keyboard focus goes after adding (the new item) or deleting (the add button).
  const [focusTarget, setFocusTarget] = useState<string | null>(null);

  useEffect(() => {
    if (!focusTarget) return;
    (focusTarget === "add" ? addButton.current : fields.current.get(focusTarget))?.focus();
    setFocusTarget(null);
  }, [focusTarget]);

  const updateItem = (itemId: string, change: Partial<Analysis["items"][number]>) =>
    onChange({ ...analysis, items: analysis.items.map((item) => item.item_id === itemId ? { ...item, ...change } : item) });

  return <Card aria-labelledby="analysis-editor-title" className={[styles.panel, "result-scroll-region"].join(" ")} tabIndex={0}>
    <h2 id="analysis-editor-title"><Icon name="check" />Corregir el repaso pedagógico</h2>
    <div className={styles.field}>
      <label htmlFor="analysis-summary">Resumen de la clase</label>
      <textarea id="analysis-summary" onChange={(event) => onChange({ ...analysis, general_summary: event.target.value })} rows={4} value={analysis.general_summary} />
    </div>
    <fieldset className={styles.items}>
      <legend>Elementos del repaso</legend>
      {analysis.items.length === 0 && <p className={styles.empty}>El repaso no tiene elementos. Puedes añadir uno.</p>}
      <ol>
        {analysis.items.map((item, index) => {
          const position = index + 1;
          return <li className={styles.item} key={item.item_id}>
            <div className={styles.field}>
              <label htmlFor={`item-content-${item.item_id}`}>Elemento {position}</label>
              <textarea id={`item-content-${item.item_id}`} onChange={(event) => updateItem(item.item_id, { content: event.target.value })} ref={(element) => { if (element) fields.current.set(item.item_id, element); else fields.current.delete(item.item_id); }} rows={2} value={item.content} />
            </div>
            <div className={styles.row}>
              <div className={styles.field}>
                <label htmlFor={`item-category-${item.item_id}`}>Categoría del elemento {position}</label>
                <select id={`item-category-${item.item_id}`} onChange={(event) => updateItem(item.item_id, { category: event.target.value as AnalysisCategory })} value={item.category}>
                  {analysisCategories.map((category) => <option key={category} value={category}>{formatAnalysisCategory(category)}</option>)}
                </select>
              </div>
              <Button onClick={() => { onChange({ ...analysis, items: analysis.items.filter((other) => other.item_id !== item.item_id) }); setFocusTarget("add"); }} type="button" variant="text">Borrar el elemento {position}</Button>
            </div>
          </li>;
        })}
      </ol>
      <Button onClick={() => { const next = addItem(analysis, "vocabulary"); onChange(next); setFocusTarget(next.items.at(-1)!.item_id); }} ref={addButton} type="button" variant="secondary">Añadir un elemento</Button>
    </fieldset>
  </Card>;
}
