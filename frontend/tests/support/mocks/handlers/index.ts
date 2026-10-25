import { authHandlers } from './auth';
import { contactHandlers } from './contact';
import { jokeHandlers } from './jokes';
import { newsletterHandlers } from './newsletter';

// The default set answers every call the app can make with a happy, seeded
// world. Tests layer data or failures on top with server.use(...).
export const handlers = [...authHandlers, ...jokeHandlers, ...newsletterHandlers, ...contactHandlers];

export { authHandlers, contactHandlers, jokeHandlers, newsletterHandlers };
