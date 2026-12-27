// Shared converter output helpers for atomic writes, subprocess scheduling and FLAC encoding.
import { renameSync, writeFileSync } from 'node:fs'
import { spawn } from 'node:child_process'

/** Replace the file atomically so readers always get a complete copy. */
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

/** Queue requests once all `vagas` (slots) are busy. Await `todas` (all jobs) at the end. */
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
