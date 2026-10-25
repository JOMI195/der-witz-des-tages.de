import { readFileSync } from 'node:fs';
import path from 'node:path';

// Read straight from seed-data/, which the backend entrypoint seeds the stack with.
const SEED_DIR = path.resolve(import.meta.dirname, '../../../../seed-data');

const load = <T>(name: string): T => JSON.parse(readFileSync(path.join(SEED_DIR, `${name}.json`), 'utf-8'));

interface SeedUser {
  username: string;
  email: string;
  password: string;
}

interface SeedJokeOfTheDay {
  text: string;
  days_ago: number;
  picture_file: string | null;
}

interface SeedReciever {
  email: string;
  is_active: boolean;
  activation_token: string;
  unsubscribe_token: string;
}

const users = load<SeedUser[]>('users');
const user = (username: string) => users.find((entry) => entry.username === username)!;

export const alice = user('seed_alice');
export const bob = user('seed_bob');
// Reserved for the destructive specs so the shared accounts stay intact.
export const carol = user('seed_carol');

export const jokesOfTheDay = load<SeedJokeOfTheDay[]>('jokes-of-the-day').sort((a, b) => a.days_ago - b.days_ago);
export const latestJokeOfTheDay = jokesOfTheDay[0];
export const galleryJokes = jokesOfTheDay.filter((entry) => entry.picture_file);

const recievers = load<SeedReciever[]>('newsletter-recievers');
export const pendingReciever = recievers.find((entry) => !entry.is_active)!;
export const activeReciever = recievers.find((entry) => entry.is_active)!;
