import type { IUser } from '@/types';

export const seedUser: IUser = {
  id: 7,
  email: 'seed.alice@der-witz-des-tages.local',
  username: 'seed_alice',
  account: { recieves_newsletter: true },
};

export const credentials = { access: 'access-token', refresh: 'refresh-token' };
