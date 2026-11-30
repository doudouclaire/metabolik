// L'étude en cours : le fichier d'étude (format de l'API) tel que la page le tient.
//
// La page ne calcule rien : elle garde le fichier d'étude, l'envoie à l'API et affiche ce qui
// revient. Le serveur calcule et oublie.

import {
  getExampleExamplesCodeGet,
  listExamplesExamplesGet,
} from './api/client'
import { errorTexts, TEXTS } from './i18n/texts'
import type { ExampleSummary, ScenarioModelInput, StudyFileInput, ValueModel } from './api/models'

export type Study = StudyFileInput

export interface ExampleList {
  examples: ExampleSummary[]
  homeCode: string
}

// Aucun nom de quartier n'est écrit ici : l'API désigne l'exemple d'accueil (`home`).
export async function loadExampleList(signal?: AbortSignal): Promise<ExampleList> {
  const list = await listExamplesExamplesGet({ signal })
  if (list.status !== 200) throw new Error(errorTexts().failed(errorTexts().what.exampleList, list.status))
  const home = list.data.find((example) => example.home)
  if (!home) throw new Error(errorTexts().noHomeExample)
  return { examples: list.data, homeCode: home.code }
}

export async function loadExample(code: string, signal?: AbortSignal): Promise<Study> {
  const study = await getExampleExamplesCodeGet(code, { signal })
  if (study.status !== 200) throw new Error(errorTexts().failed(errorTexts().what.example(code), study.status))
  return study.data
}

/**
 * « Partir d'un quartier vide » : l'exemple d'accueil privé de ses données de projet.
 *
 * Les boîtes clés (propres au projet) sont retirées : elles deviennent « non renseignées », jamais
 * zéro. Les paramètres de référence (régionaux, de littérature) restent préremplis avec les
 * valeurs de l'exemple d'accueil (16 novembre 2026). Le profil et le choix
 * des ratios de référence viennent du fichier de l'exemple : la page n'en invente aucun.
 */
export function emptyStudy(home: Study, keyIdentifiers: ReadonlySet<string>, title: string): Study {
  const values = Object.fromEntries(
    Object.entries(home.inputs.values).filter(([identifier]) => !keyIdentifiers.has(identifier)),
  )
  return {
    ...home,
    title,
    description: '',
    inputs: { ...home.inputs, district: 'new_district', values },
    scenarios: [],
  }
}

/**
 * L'étude avec une boîte changée (`null` : boîte vidée, la donnée est retirée).
 *
 * Une boîte vidée devient « non renseignée » (aucune ligne dans le fichier), jamais 0. L'étude
 * d'origine n'est pas modifiée : un nouvel objet déclenche le recalcul.
 */
export function withValue(study: Study, identifier: string, value: ValueModel | null): Study {
  const values = { ...study.inputs.values }
  if (value === null) delete values[identifier]
  else values[identifier] = value
  return { ...study, inputs: { ...study.inputs, values } }
}

// --- Scénarios (S79, S85 ; 16 novembre 2026) ---
//
// La page tient l'existant (`Study`, sans scénario) et la liste des scénarios à part. Un scénario
// est une copie de l'existant aux boîtes modifiées : il ne garde que ses modifications, jamais une
// copie complète, et chacun part de l'existant, jamais de l'autre (S85).

export type Scenario = ScenarioModelInput
export const MAX_SCENARIOS = 2
export const SCENARIO_LETTERS = ['A', 'B']

/**
 * La première lettre libre : celle dont le nom par défaut (« Scénario A ») n'est pas déjà pris.
 * Compter les scénarios ne suffit pas : après avoir supprimé A, il reste B, et le prochain doit
 * s'appeler A, pas B une seconde fois. Les noms des deux langues sont comparés, car un scénario
 * créé en français garde son nom si le visiteur passe à l'anglais.
 */
export function nextScenarioLetter(scenarios: Scenario[]): string {
  const taken = new Set(scenarios.map((s) => s.name))
  const isFree = (letter: string) =>
    !taken.has(TEXTS.fr.tabs.scenarioName(letter)) && !taken.has(TEXTS.en.tabs.scenarioName(letter))
  return SCENARIO_LETTERS.find(isFree) ?? SCENARIO_LETTERS[scenarios.length]
}

export function newScenario(name: string): Scenario {
  return { name, description: '', changes: [] }
}

/** Les valeurs d'un scénario : celles de l'existant, remplacées par ses modifications. */
export function scenarioValues(base: Study, scenario: Scenario): Record<string, ValueModel> {
  const values = { ...base.inputs.values }
  for (const change of scenario.changes ?? []) values[change.identifier] = change.value
  return values
}

/**
 * Le scénario vu comme un quartier ordinaire (sans scénario) : la page le calcule et le dessine
 * comme l'existant, avec les mêmes boîtes manquantes et les mêmes messages.
 */
export function scenarioStudy(base: Study, scenario: Scenario, title?: string): Study {
  return {
    ...base,
    // Le titre du dessin : « Quartier — Scénario A » ; dans la comparaison de deux quartiers, le nom
    // du second quartier seul (« République »), qui n'est pas un scénario du premier.
    title: title ?? `${base.title ?? ''} — ${scenario.name}`,
    scenarios: [],
    inputs: { ...base.inputs, values: scenarioValues(base, scenario) },
  }
}

/** L'étude complète envoyée pour la comparaison : l'existant et ses scénarios. */
export const fullStudy = (base: Study, scenarios: Scenario[]): Study => ({ ...base, scenarios })

// Deux valeurs sont « les mêmes » si le visiteur n'a rien changé de ce que le moteur lit.
export const sameValue = (a: ValueModel | undefined, b: ValueModel | undefined): boolean =>
  JSON.stringify([a?.status, a?.number, a?.estimation_method, a?.source, a?.comment]) ===
  JSON.stringify([b?.status, b?.number, b?.estimation_method, b?.source, b?.comment])

/**
 * Le scénario avec une boîte changée. Une valeur égale à celle de l'existant n'est pas une
 * modification : elle est retirée de la liste. La justification est facultative (16 novembre
 * 2026) ; le serveur en exige une, la page écrit alors une phrase par défaut.
 */
export function withScenarioChange(
  scenario: Scenario,
  identifier: string,
  value: ValueModel | null,
  baseValue: ValueModel | undefined,
  justificationText: string,
): Scenario {
  const previous = scenario.changes?.find((change) => change.identifier === identifier)
  const others = (scenario.changes ?? []).filter((change) => change.identifier !== identifier)
  if (value === null || sameValue(value, baseValue)) return { ...scenario, changes: others }
  const justification = previous?.justification ?? justificationText
  return { ...scenario, changes: [...others, { identifier, value, justification }] }
}

/**
 * Un autre quartier vu comme un scénario du premier : une modification par boîte dont la valeur
 * diffère. L'onglet Comparer fait alors tout le travail, et les écarts restent ceux du moteur (S84).
 *
 * Un scénario ne sait pas retirer une valeur (S79) : si `base` a une boîte remplie que `other` n'a
 * pas, la comparaison est refusée, jamais faite en silence avec la valeur de `base`.
 */
export function districtAsScenario(base: Study, other: Study, name: string, justification: string): Scenario {
  const baseValues = base.inputs.values
  const otherValues = other.inputs.values
  if (Object.keys(baseValues).some((identifier) => !(identifier in otherValues))) {
    throw new Error(errorTexts().districtsNotComparable)
  }
  const changes = Object.entries(otherValues)
    .filter(([identifier, value]) => !sameValue(value, baseValues[identifier]))
    .map(([identifier, value]) => ({ identifier, value, justification }))
  return { name, description: '', changes }
}

/** Le scénario sans la modification d'une boîte : elle retrouve la valeur de l'existant. */
export const withoutScenarioChange = (scenario: Scenario, identifier: string): Scenario => ({
  ...scenario,
  changes: (scenario.changes ?? []).filter((change) => change.identifier !== identifier),
})
