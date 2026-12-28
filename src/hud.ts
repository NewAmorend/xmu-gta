// One span per 　 separated hint, so a narrow footer wraps between hints
// instead of through one whatever the engine allows around keep-all.
export function hintNodes(prompt: string): (string | HTMLElement)[] {
  const parts = prompt.split(/(　+|\n)/)
  for (let i = 1; i + 2 < parts.length; i += 2)
    if (parts[i][0] === '　' && parts[i + 1] === '·' && parts[i + 2][0] === '　') {
      // "A　·　B" keeps the dot with A, so a wrapped line never opens with "·".
      parts[i - 1] += parts[i] + '·'
      parts.splice(i, 2)
    }
  return parts.filter(Boolean).map(part => /^(　+|\n)$/.test(part) ? part : span(part))
}
const span = (textContent: string) => Object.assign(document.createElement('span'), { textContent })
