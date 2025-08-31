// frontend/__tests__/LoginPage.test.tsx

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import LoginPage from '../app/login/page';

// Mock the Next.js router, as the component uses it
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: jest.fn(),
  }),
}));

describe('LoginPage', () => {
  // Test 1: Check if the component renders correctly
  it('renders the email and password fields', () => {
    render(<LoginPage />);

    // Check for the email input by its label
    expect(screen.getByLabelText(/e-mail/i)).toBeInTheDocument();
    
    // Check for the password input by its label
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
    
    // Check for the login button
    expect(screen.getByRole('button', { name: /login/i })).toBeInTheDocument();
  });

  // Test 2: Check the client-side validation
  it('shows an error message if fields are empty on submit', async () => {
    render(<LoginPage />);
    
    // Find the login button
    const loginButton = screen.getByRole('button', { name: /login/i });
    
    // Simulate a user clicking the button
    fireEvent.click(loginButton);
    
    // Check if the error message appears in the document
    // We use findByText because the message appears asynchronously after the click
    const errorMessage = await screen.findByText(/both email and password are required/i);
    expect(errorMessage).toBeInTheDocument();
  });
});