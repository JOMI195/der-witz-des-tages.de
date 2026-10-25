import { describe, expect, it } from 'vitest';
import migrations from '@/store/migrations';
import { rootState } from '@tests/helpers';
import { jokeOfTheDay } from '@tests/fixtures';
import type { RootState } from '@/store';

type Migration = (state: RootState) => RootState;
const migrate = (version: number, state: RootState) => (migrations[version] as unknown as Migration)(state);

describe('persist migrations', () => {
  it('2 adds the closed login dialog', () => {
    const state = rootState();
    // @ts-expect-error simulating a state from before the dialog existed
    delete state.ui.navigation.dialogs;

    expect(migrate(2, state).ui.navigation.dialogs).toEqual({ loginOptions: { open: false } });
  });

  it('3 resets a stale joke of the day', () => {
    const state = rootState({ entities: { jokes: { joke_of_the_day: jokeOfTheDay } } });

    expect(migrate(3, state).entities.jokes.joke_of_the_day.text).toBe('');
  });

  it('4 adds joke_of_the_day_created_at and keeps the rest', () => {
    const state = rootState({ entities: { jokes: { joke_of_the_day: jokeOfTheDay } } });

    const migrated = migrate(4, state).entities.jokes.joke_of_the_day;

    expect(migrated.text).toBe(jokeOfTheDay.text);
    expect(migrated.joke_of_the_day_created_at).toBeNull();
  });
});
