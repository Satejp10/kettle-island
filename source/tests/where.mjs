// Where the website is, and where the tests put their pictures. SITE in the environment points them at another copy.
import fs from 'fs'; import { fileURLToPath } from 'url';
export const SITE = process.env.SITE || fileURLToPath(new URL('../../docs', import.meta.url)), SHOTS = fileURLToPath(new URL('../work/shots', import.meta.url)); fs.mkdirSync(SHOTS, { recursive: true });
