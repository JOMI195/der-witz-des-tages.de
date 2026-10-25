export interface ICoreUser {
    id: number;
    email: string;
    username: string;
}

export const isICoreUser = (obj: unknown): obj is ICoreUser => {
    if (typeof obj !== 'object' || obj === null) return false;
    const candidate = obj as ICoreUser;
    return (
        typeof candidate.id === 'number' &&
        typeof candidate.email === 'string' &&
        typeof candidate.username === 'string'
    );
}

export interface ICoreUserCredentials {
    refresh: string;
    access: string;
}

export const isICoreUserCredentials = (obj: unknown): obj is ICoreUserCredentials => {
    if (typeof obj !== 'object' || obj === null) return false;
    const candidate = obj as ICoreUserCredentials;
    return (
        typeof candidate.refresh === 'string' &&
        typeof candidate.access === 'string'
    );
}

export interface IUserAccount {
    recieves_newsletter: boolean;
}

export interface IUser extends ICoreUser {
    account: IUserAccount;
}

export interface IPatchUserForm {
    username: string;
    account: IUserAccount;
}

export interface ISetUserPasswortForm {
    "new_password": string;
    "re_new_password": string;
    "current_password": string;
}
