// frontend/__tests__/HomePage.test.tsx

import React from 'react';
import { render, screen } from '@testing-library/react';
import HomePage from '../app/page'; // Adjust path if needed

describe('HomePage', () => {
  it('renders the main heading', () => {
    // 1. Render the component
    render(<HomePage />);

    // 2. Find the heading element by its text content
    // The 'i' flag makes the text match case-insensitive
    const heading = screen.getByRole('heading', {
      name: /the smartest way to organize your home/i,
    });

    // 3. Assert that the heading is in the document
    expect(heading).toBeInTheDocument();
  });
});