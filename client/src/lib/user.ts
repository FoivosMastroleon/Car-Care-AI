// The username is optional, so anywhere a person is shown by name, fall back to their email.
type Person = { username: string | null; email: string };

export const displayName = (person: Person) => person.username ?? person.email;

export const initial = (person: Person) => displayName(person).charAt(0).toUpperCase();
