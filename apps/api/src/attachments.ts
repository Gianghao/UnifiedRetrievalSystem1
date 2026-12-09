import { createHash } from 'node:crypto';
import { extname } from 'node:path';

export const MAX_ATTACHMENT_BYTES = 20 * 1024 * 1024;

const EXTENSION_TYPES: Record<string, string> = {
  '.pdf': 'application/pdf',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.gif': 'image/gif', '.webp': 'image/webp',
  '.mp3': 'audio/mpeg', '.mp2': 'audio/mpeg', '.mpga': 'audio/mpeg', '.wav': 'audio/wav', '.wave': 'audio/wav',
  '.m4a': 'audio/mp4', '.aac': 'audio/aac', '.flac': 'audio/flac', '.oga': 'audio/ogg', '.ogg': 'audio/ogg', '.opus': 'audio/ogg',
  '.mp4': 'video/mp4', '.m4v': 'video/mp4', '.mov': 'video/quicktime', '.3gp': 'video/3gpp', '.3g2': 'video/3gpp2',
  '.webm': 'video/webm', '.mkv': 'video/x-matroska', '.avi': 'video/x-msvideo', '.mpg': 'video/mpeg', '.mpeg': 'video/mpeg',
};

const MIME_ALIASES: Record<string, string> = {
  'audio/mp3': 'audio/mpeg', 'audio/x-mp3': 'audio/mpeg', 'audio/mpeg3': 'audio/mpeg',
  'audio/x-wav': 'audio/wav', 'audio/wave': 'audio/wav', 'audio/x-m4a': 'audio/mp4',
  'audio/x-flac': 'audio/flac', 'video/x-m4v': 'video/mp4', 'video/x-matroska': 'video/x-matroska',
};

export function identifyAttachment(bytes: Buffer, declared: string, filename = ''): string | null {
  const starts = (hex: string) => bytes.subarray(0, hex.length / 2).equals(Buffer.from(hex, 'hex'));
  const ascii = (offset: number, length: number) => bytes.subarray(offset, offset + length).toString('ascii');
  const ext = extname(filename).toLowerCase();
  const rawDeclared = declared.trim().toLowerCase().split(';', 1)[0];
  const mime = MIME_ALIASES[rawDeclared] || rawDeclared;
  const requested = mime && mime !== 'application/octet-stream' ? mime : EXTENSION_TYPES[ext] || mime;
  const permits = (type: string) => !requested || requested === 'application/octet-stream' || requested === type ||
    (requested.startsWith('audio/') && type.startsWith('audio/')) ||
    (requested.startsWith('video/') && type.startsWith('video/'));

  if (ascii(0, 5) === '%PDF-' && permits('application/pdf')) return 'application/pdf';
  if (starts('ffd8ff') && permits('image/jpeg')) return 'image/jpeg';
  if (starts('89504e470d0a1a0a') && permits('image/png')) return 'image/png';
  if (['GIF87a', 'GIF89a'].includes(ascii(0, 6)) && permits('image/gif')) return 'image/gif';
  if (ascii(0, 4) === 'RIFF' && ascii(8, 4) === 'WEBP' && permits('image/webp')) return 'image/webp';

  if (ascii(0, 4) === 'RIFF' && ascii(8, 4) === 'WAVE' && permits('audio/wav')) return 'audio/wav';
  if (ascii(0, 4) === 'FORM' && ['AIFF', 'AIFC'].includes(ascii(8, 4)) && permits('audio/aiff')) return 'audio/aiff';
  if (ascii(0, 4) === 'fLaC' && permits('audio/flac')) return 'audio/flac';
  if ((ascii(0, 3) === 'ID3' || (bytes.length >= 2 && bytes[0] === 0xff && (bytes[1] & 0xe0) === 0xe0)) && permits('audio/mpeg')) return 'audio/mpeg';
  if (bytes.length >= 2 && bytes[0] === 0xff && (bytes[1] & 0xf6) === 0xf0 && permits('audio/aac')) return 'audio/aac';
  if (ascii(0, 4) === 'OggS') {
    const type = requested.startsWith('video/') || ext === '.ogv' ? 'video/ogg' : 'audio/ogg';
    if (permits(type)) return type;
  }
  if (starts('1a45dfa3')) {
    const type = requested.startsWith('video/') || ['.mkv', '.webm'].includes(ext) ? (ext === '.mkv' ? 'video/x-matroska' : 'video/webm') : 'audio/webm';
    if (permits(type)) return type;
  }
  if (ascii(4, 4) === 'ftyp') {
    const type = requested.startsWith('audio/') || ['.m4a', '.aac'].includes(ext) ? 'audio/mp4' : ext === '.mov' ? 'video/quicktime' : requested.startsWith('video/') ? requested : 'video/mp4';
    if (permits(type)) return type;
  }
  if (ascii(0, 4) === 'RIFF' && ascii(8, 4) === 'AVI ' && permits('video/x-msvideo')) return 'video/x-msvideo';
  if (starts('000001ba') && permits('video/mpeg')) return 'video/mpeg';
  return null;
}

export function attachmentHash(bytes: Buffer): string {
  return createHash('sha256').update(bytes).digest('hex');
}
