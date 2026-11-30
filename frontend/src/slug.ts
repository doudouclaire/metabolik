// Un texte réduit à des lettres, chiffres et tirets (identifiants de titres, noms de fichiers).

export const slug = (text: string): string =>
  text.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
