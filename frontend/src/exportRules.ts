// Qui a le droit d'exporter ? (décision du 20 novembre 2026)
//
// Les données de Noisy-Champs et de République ne peuvent être exportées ni en PDF ni en SVG :
// toute étude COMMENCÉE par un exemple reste non exportable, même modifiée, scénarios compris, et
// la comparaison des deux quartiers aussi. Un quartier parti de « vide » s'exporte : ses paramètres
// de référence sont des valeurs régionales et de littérature.
//
// C'est LE SEUL ENDROIT à changer après la décision du 23 novembre 2026 sur les données publiables.
// Attention : cette règle cache des boutons, elle ne protège pas les données (l'API envoie déjà les
// exemples au navigateur) ; une vraie protection se ferait côté serveur.

/** D'où part l'étude en cours. */
export type Origin = 'example' | 'empty'

export const exportAllowed = (origin: Origin): boolean => origin === 'empty'
