// frontend/jest.setup.js
require('@testing-library/jest-dom');

// Mockeamos la función scrollIntoView para todos los tests de Jest.
window.HTMLElement.prototype.scrollIntoView = jest.fn();