export const UI = { answers: [] };
class F { title() { return this; } body() { return this; } button() { return this; } button1() { return this; } button2() { return this; } async show() { return { canceled: false, selection: UI.answers.shift() }; } }
export class ActionFormData extends F {} export class MessageFormData extends F {}
