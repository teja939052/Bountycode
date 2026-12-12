export function withinStorageBudget<T>(operation:()=>T|Promise<T>,ms?:number):Promise<T|undefined>;
