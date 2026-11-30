// Une boîte de la page : libellé, saisie, unité, et un menu ⋯ (maquette A, 16 novembre 2026).
//
// Le statut n'est montré que s'il est à signaler : rien pour une valeur
// déclarée ; une étiquette pour estimée, zéro explicite, inconnue. Les règles de saisie sont dans
// `inputEdit.ts`. Les boîtes dont le moteur V1 impose la valeur restent en lecture seule.

import { LONG_TEXT } from '../limits'
import { useId, useState } from 'react'
import type { CatalogueEntry, ValueModel } from '../api/models'
import { choiceLabel, entryLabel, entryUnit } from '../catalogue'
import { beforeText, formatInputValue } from '../format'
import { useLanguage, type Lang } from '../i18n/LanguageContext'
import { TEXTS } from '../i18n/texts'
import { buildValue, draftFrom, isZero, type Draft } from '../inputEdit'

// Dans un scénario : les valeurs de l'existant, les boîtes modifiées, et le retour à l'existant.
export interface ScenarioView {
  base: Record<string, ValueModel>
  modified: ReadonlySet<string>
  revert: (identifier: string) => void
}

function hoverText(entry: CatalogueEntry, lang: Lang): string {
  const engine = entry.engine_value!
  const exact =
    engine.number != null
      ? `${TEXTS[lang].inputBox.exactValue} : ${formatInputValue(engine.number, entry.percent === true, lang)} ${entryUnit(entry, lang)}`
      : ''
  return [exact.trim(), engine.note, engine.source].filter(Boolean).join(' — ')
}

// La seule boîte non modifiable (décision S65) : le moteur n'applique aucun rebut à la production
// « autres », qui est exportée telle quelle. Le titre au survol dit pourquoi. Toutes les autres
// boîtes du moteur sont modifiables (16 novembre 2026).
function EngineBox({ entry }: { entry: CatalogueEntry }) {
  const { lang, t } = useLanguage()
  const engine = entry.engine_value!
  const applied = engine.number != null
  return (
    <li className="box box-engine">
      <div className="box-row">
        <span className="box-label">{entryLabel(entry, lang)}</span>
        <span className="box-field" title={hoverText(entry, lang)}>
          {applied ? (
            <span className="box-number">
              {formatInputValue(engine.number!, entry.percent === true, lang, true)}
            </span>
          ) : (
            <span className="box-missing">{t.inputBox.notApplied}</span>
          )}
          {applied && entryUnit(entry, lang) && <span className="unit">{entryUnit(entry, lang)}</span>}
        </span>
      </div>
    </li>
  )
}

// Pas d'étiquette « zéro explicite » : un 0 tapé se lit tout seul.
const STATUS_TAG = { estimated: 'estimated', unknown: 'unknown' } as const

function EditableBox({
  entry,
  value,
  onChange,
  missing,
  notApplicable = false,
  scenario,
}: {
  entry: CatalogueEntry
  value: ValueModel | undefined
  onChange: (identifier: string, value: ValueModel | null) => void
  missing: boolean
  // Usage sans bâtiment : la boîte n'a pas d'objet (`notApplicable.ts`).
  notApplicable?: boolean
  scenario?: ScenarioView
}) {
  const { lang, t } = useLanguage()
  const id = useId()
  const modified = scenario?.modified.has(entry.identifier) === true
  const engine = entry.engine_value?.number != null ? entry.engine_value : null
  // Boîte préremplie par le moteur V1 (durée de vie des arbres, consommation, compostage) : elle
  // montre la valeur du moteur comme n'importe quelle valeur de référence ; rien n'est envoyé tant
  // que le visiteur n'y touche pas, et sa valeur remplace alors celle du moteur.
  const engineDefaultText = engine ? formatInputValue(engine.number!, entry.percent === true, lang, true) : ''
  const [draft, setDraft] = useState<Draft>(() => {
    const initial = draftFrom(entry, value, lang)
    return value || !engine ? initial : { ...initial, text: engineDefaultText }
  })
  const [menuOpen, setMenuOpen] = useState(false)
  const [detailsOpen, setDetailsOpen] = useState(false)
  const built = buildValue(entry, draft, lang)

  // Chaque action du visiteur met à jour le brouillon, puis envoie la valeur si elle est complète.
  function update(typed: Draft) {
    // Une justification de zéro ne survit pas à un changement de valeur : si le visiteur retape 0
    // plus tard, la question est reposée (jamais l'ancienne justification, peut-être périmée).
    const next = isZero(entry, typed, lang) || typed.why === '' ? typed : { ...typed, why: '' }
    setDraft(next)
    const result = buildValue(entry, next, lang)
    if (result.kind === 'value') onChange(entry.identifier, result.value)
    else if (result.kind === 'empty') onChange(entry.identifier, null)
  }

  // Choisir une autre option du menu referme « Source et commentaire » et efface ce qui y avait
  // été commencé (16 novembre 2026) : le visiteur a changé d'avis.
  const choose = (change: Partial<Draft>) => {
    setMenuOpen(false)
    setDetailsOpen(false)
    update({ ...draft, source: '', comment: '', why: '', ...change })
  }

  const tagKey = built.kind === 'value' ? STATUS_TAG[built.value.status as keyof typeof STATUS_TAG] : undefined
  const tag = tagKey ? t.inputBox[tagKey] : undefined
  const placeholder =
    draft.mode === 'unknown' ? t.inputBox.unknown
    : engine ? engineDefaultText
    : missing ? t.inputBox.toComplete : t.inputBox.notFilled
  const problem = built.kind === 'invalid' ? built.message : null
  const waiting = built.kind === 'wait' ? built.hint : null

  // Usage sans bâtiment (S94) : la boîte est grisée et ne se modifie pas ; sa valeur éventuelle est
  // gardée (elle revient si l'usage revient) mais l'API l'écarte du calcul.
  if (notApplicable) {
    return (
      <li className="box box-not-applicable">
        <div className="box-row">
          <label className="box-label" htmlFor={id}>{entryLabel(entry, lang)}</label>
          <span className="box-field" title={t.inputBox.notApplicableTitle}>
            <input id={id} type="text" className="box-input" value={t.inputBox.notApplicable} disabled readOnly />
          </span>
        </div>
      </li>
    )
  }

  return (
    <li
      className={['box', missing && 'box-required', modified && 'box-modified'].filter(Boolean).join(' ')}
      onKeyDown={(event) => event.key === 'Escape' && setMenuOpen(false)}
    >
      <div className="box-row">
        <label className="box-label" htmlFor={id}>
          {entryLabel(entry, lang)}
        </label>
        <span className="box-field" title={engine ? hoverText(entry, lang) : undefined}>
          {entry.choices?.length ? (
            <select
              id={id}
              value={draft.mode === 'unknown' ? '' : draft.text}
              onChange={(event) => update({ ...draft, text: event.target.value, mode: 'normal' })}
            >
              <option value="">{placeholder}</option>
              {entry.choices.map((choice) => (
                <option key={choice.value} value={String(choice.value)}>
                  {choiceLabel(choice, lang)}
                </option>
              ))}
            </select>
          ) : (
            <input
              id={id}
              type="text"
              inputMode="decimal"
              autoComplete="off"
              className="box-input"
              value={draft.text}
              placeholder={placeholder}
              aria-invalid={problem !== null}
              onChange={(event) =>
                update({ ...draft, text: event.target.value, mode: draft.mode === 'unknown' ? 'normal' : draft.mode })
              }
            />
          )}
          {entryUnit(entry, lang) && <span className="unit">{entryUnit(entry, lang)}</span>}
          {tag && <span className="tag">{tag}</span>}
          <button
            type="button"
            className="box-menu-button"
            aria-label={t.inputBox.menuLabel(entryLabel(entry, lang))}
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen(!menuOpen)}
          >
            ⋯
          </button>
        </span>
      </div>

      {modified && scenario && (
        <p className="box-before">
          {t.inputBox.before} {beforeText(entry, scenario.base[entry.identifier], lang)}
          <button
            type="button"
            className="box-revert"
            aria-label={t.inputBox.revertLabel(entryLabel(entry, lang))}
            title={t.inputBox.revertTitle}
            onClick={() => scenario.revert(entry.identifier)}
          >
            ↺
          </button>
        </p>
      )}

      {menuOpen && (
        <ul className="box-menu">
          {draft.mode === 'estimated' ? (
            <li><button type="button" onClick={() => choose({ mode: 'normal', method: '' })}>{t.inputBox.removeEstimate}</button></li>
          ) : (
            <li><button type="button" onClick={() => choose({ mode: 'estimated' })}>{t.inputBox.isEstimate}</button></li>
          )}
          {draft.mode !== 'unknown' && !engine && (
            <li><button type="button" onClick={() => choose({ mode: 'unknown', text: '', why: '', method: '' })}>{t.inputBox.dontKnow}</button></li>
          )}
          <li>
            <button
              type="button"
              onClick={() => {
                if (!engine) return choose({ mode: 'normal', text: '', method: '', why: '', source: '', comment: '' })
                // retour à la valeur de référence : on retire la surcharge, rien n'est envoyé
                setMenuOpen(false)
                setDetailsOpen(false)
                setDraft({ text: engineDefaultText, mode: 'normal', method: '', why: '', source: '', comment: '' })
                onChange(entry.identifier, null)
              }}
            >
              {engine ? t.inputBox.backToReference : t.inputBox.emptyBox}
            </button>
          </li>
          {isZero(entry, draft, lang) && (
            <li><button type="button" onClick={() => { setMenuOpen(false); setDetailsOpen(true) }}>{t.inputBox.justifyZero}</button></li>
          )}
          <li>
            <button
              type="button"
              onClick={() => {
                setMenuOpen(false)
                // refermer sans rien garder : source et commentaire sont effacés
                if (detailsOpen) update({ ...draft, source: '', comment: '', why: '' })
                setDetailsOpen(!detailsOpen)
              }}
            >
              {detailsOpen ? t.inputBox.removeSourceComment : t.inputBox.sourceComment}
            </button>
          </li>
        </ul>
      )}

      {draft.mode === 'estimated' && (
        <label className="box-extra">
          {t.inputBox.estimationMethod}
          <input
            type="text"
            maxLength={LONG_TEXT}
            value={draft.method}
            placeholder={t.inputBox.methodPlaceholder}
            onChange={(event) => update({ ...draft, method: event.target.value })}
          />
        </label>
      )}
      {detailsOpen && (
        <div className="box-extra">
          {isZero(entry, draft, lang) && (
            <label>
              {t.inputBox.zeroJustification}
              <input
                type="text"
                maxLength={LONG_TEXT}
                value={draft.why}
                placeholder={t.inputBox.zeroPlaceholder}
                onChange={(event) => update({ ...draft, why: event.target.value })}
              />
            </label>
          )}
          <label>
            {t.inputBox.source}
            <input type="text" maxLength={LONG_TEXT} value={draft.source} onChange={(event) => update({ ...draft, source: event.target.value })} />
          </label>
          <label>
            {t.inputBox.comment}
            <input type="text" maxLength={LONG_TEXT} value={draft.comment} onChange={(event) => update({ ...draft, comment: event.target.value })} />
          </label>
        </div>
      )}
      {problem && <p className="box-note error" role="alert">{problem} {t.inputBox.notTaken}</p>}
      {waiting && <p className="box-note" role="status">{waiting}</p>}
    </li>
  )
}

export function InputBox({
  entry,
  value,
  onChange,
  missing,
  notApplicable = false,
  scenario,
}: {
  entry: CatalogueEntry
  value: ValueModel | undefined
  onChange: (identifier: string, value: ValueModel | null) => void
  missing: boolean
  // Usage sans bâtiment : la boîte n'a pas d'objet (`notApplicable.ts`).
  notApplicable?: boolean
  scenario?: ScenarioView
}) {
  if (entry.engine_value && entry.engine_value.number == null) return <EngineBox entry={entry} />
  return (
    <EditableBox entry={entry} value={value} onChange={onChange} missing={missing} notApplicable={notApplicable} scenario={scenario} />
  )
}
