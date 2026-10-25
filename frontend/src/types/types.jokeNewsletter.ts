export interface INewsletterRecieverSubscribeResponse {
    reciever: string;
}

export const isINewsletterRecieverSubscribeResponse = (obj: unknown): obj is INewsletterRecieverSubscribeResponse => {
    return (
        typeof obj === 'object' && obj !== null &&
        typeof (obj as INewsletterRecieverSubscribeResponse).reciever === 'string'
    );
}
