// Восстановление букв по модели KazNERD.
const letters = {а:"аә", г:"гғ", к:"кқ", н:"нң", о:"оө", у:"уұү", х:"хһ", и:"иі"}
const endings = ("ларыңыз леріңіз лардың лердің дардың дердің тардың тердің " +
  "ның нің дың дің тың тің лар лер дар дер тар тер мын мін сың сің сыңдар сіңдер " +
  "ға ге қа ке да де та те ым ім ын ін ымның імнің ы і м ң").split(" ").sort((a,b) => b.length-a.length)
const tokens = /(?:https?:\/\/|www\.|@|[\p{L}\p{N}_.-]+@|[\p{L}\p{N}_.-]+\.(?:[a-z]{2,}|қаз|рф)(?![\p{L}\p{N}_]))\S*|(?<![\p{L}\p{N}_])([а-яёәғқңөұүһі]+)(?![\p{L}\p{N}_])/giu

function fold(word) {
  return word.replace(/[әғқңөұүһі]/g, c => "агкноуухи"["әғқңөұүһі".indexOf(c)])
}
function harmony(c) {
  if ("әеөүі".includes(c)) return 1
  return "аоұы".includes(c) ? -1 : 0
}
function best(items, score) {
  return items.reduce((a,b) => score(b) > score(a) ? b : a)
}

class Normalizer {
  constructor(data) {
    this.data = data
    this.ru = new Set(data.ru)
    this.ru.delete("он")
    this.lex = new Map()
    const words = Object.keys(data.counts)
    for (const w of words) {
      const key = fold(w)
      if (!this.lex.has(key)) this.lex.set(key, [])
      this.lex.get(key).push(w)
    }
    if (data.use_y) for (const w of words) {
      const key = fold(w.replaceAll("і", "ы"))
      if (!this.lex.has(key)) this.lex.set(key, this.lex.get(fold(w)))
    }
  }
  known(word) {
    return (this.lex.get(fold(word)) || []).filter(w => [...word].every((a,i) =>
      (letters[a] || a).includes(w[i]) || (a === "ы" && w[i] === "і")))
  }
  guess(word) {
    let beam = [[0, "^^", 0]]
    for (const ch of word + "$") {
      const choices = []
      for (const [score,start,tone] of beam) {
        const p = start.slice(-2)
        for (const c of letters[ch] || ch) {
          const n = this.data.grams[p+c] || 0
          let value = score + Math.log((n+0.1) / ((this.data.prefix[p] || 0)+5))
          if (harmony(c)*tone < 0) value -= 2
          choices.push([value, start+c, harmony(c) || tone])
        }
      }
      choices.sort((a,b) => b[0]-a[0] || (a[1] < b[1] ? 1 : -1))
      beam = choices.slice(0,6)
    }
    const [score,text] = beam[0]
    if (beam.length > 1 && score-beam[1][0] >= 2 && score > -3*word.length) return text.slice(2,-1)
    return word
  }
  unknown(word) {
    if (word.length < 4 || word.length > 40) return word
    let odds = 0
    const text = "^"+word
    for (let i=0; i<word.length; i++) odds += this.data.odds[text.slice(i,i+2)] || 0
    for (const end of endings) {
      const root = word.slice(0,-end.length)
      if (root.length < 3 || !word.endsWith(fold(end))) continue
      if (this.ru.has(root)) return end.length > 1 ? root+end : word
      const stems = this.known(root)
      if (stems.length && odds < 0) {
        const stem = best(stems, w => this.data.counts[w])
        const tone = [...stem].reverse().map(harmony).find(Boolean) || 0
        if (tone*harmony(end[0]) >= 0) return stem+end
      }
    }
    return odds >= 0 ? word : this.guess(word)
  }
  options(word) {
    if (this.ru.has(word)) return [word]
    const found = this.known(word)
    return found.length ? found : [this.unknown(word)]
  }
  path(line) {
    const {counts,pairs} = this.data
    let scores = {"":0}
    const steps = []
    for (const word of line) {
      const current = {}, back = {}
      for (const b of this.options(word)) {
        const n = counts[b] || 1
        for (const [a,score] of Object.entries(scores)) {
          const pair = pairs[a+" "+b] || 0
          const value = score + Math.log(n) + Math.log1p(300000*pair / ((counts[a] || 1)*n))
          if (!(b in current) || value > current[b]) {
            current[b] = value
            back[b] = a
          }
        }
      }
      steps.push(back)
      scores = current
    }
    let last = best(Object.keys(scores), w => scores[w])
    return steps.reverse().map(back => {
      const w = last
      last = back[w]
      return w
    }).reverse()
  }
  normalize(text, onWord) {
    const matches = [...text.matchAll(tokens)].filter(m => m[1])
    const line = matches.map(m => m[0].toLowerCase())
    const out = this.path(line)
    let result = "", pos = 0
    matches.forEach(([raw], i) => {
      const start = matches[i].index
      const word = [...out[i]].map((c,j) => raw[j] === line[i][j] ? c : c.toUpperCase()).join("")
      if (onWord) onWord(start,raw,word,this.options(line[i]))
      result += text.slice(pos,start)+word
      pos = start+raw.length
    })
    return result + text.slice(pos)
  }
}
if (typeof module !== "undefined") module.exports = Normalizer
