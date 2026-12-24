// O que os conversores gravam: troca de arquivo de uma vez, fila de programas e som em FLAC.
import { renameSync, writeFileSync } from 'node:fs'
import { spawn } from 'node:child_process'

/** Troca o arquivo de uma vez: quem lê nunca vê metade. */
export function gravar(destino, dados) { writeFileSync(destino + '.tmp', dados); renameSync(destino + '.tmp', destino) }

export function rodar(programa, args, entrada) {
  return new Promise((ok, erro) => {
    const p = spawn(programa, args, { stdio: ['pipe', 'ignore', 'pipe'] })
    let texto = ''
    p.stderr.on('data', d => { texto += d })
    p.stdin.on('error', () => {})
    p.on('error', erro)
    p.on('close', c => c === 0 ? ok() : erro(new Error(`${programa} saiu com ${c}: ${texto.slice(-400)}`)))
    p.stdin.end(entrada)
  })
}

/** Fila simples: segura quem pede quando já há `vagas` rodando. `todas` é o que esperar no fim. */
export function criarFila(vagas) {
  const rodando = new Set(), todas = []
  return { todas, async fila(tarefa) {
    while (rodando.size >= vagas) await Promise.race(rodando)
    const p = tarefa().finally(() => rodando.delete(p))
    rodando.add(p)
    p.catch(() => {})
    todas.push(p)
  } }
}

export async function flac(destino, { taxa, pcm }) {
  await rodar('ffmpeg', ['-v', 'error', '-y', '-f', 's16le', '-ar', String(taxa), '-ac', '1', '-i', 'pipe:0',
    '-c:a', 'flac', '-compression_level', '8', '-bitexact', '-map_metadata', '-1', '-f', 'flac', destino + '.tmp'], pcm)
  renameSync(destino + '.tmp', destino)
}
