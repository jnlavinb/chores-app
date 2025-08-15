import Link from 'next/link';

export default function HomePage() {
  return (
    // Main container to center content and set the background color
    <main className="flex flex-col items-center justify-center min-h-[90vh] bg-yellow-400 text-center p-8">

      {/* Logo Placeholder */}
      <div className="mb-6">
        <div className="w-20 h-20 bg-white rounded-full flex items-center justify-center font-bold text-gray-700 shadow-lg">
          LOGO
        </div>
      </div>

      {/* Headline */}
      <h1 className="text-4xl md:text-6xl font-bold text-gray-800">
        The Smartest Way to Organize Your Home
      </h1>

      {/* Subheading */}
      <p className="mt-4 text-lg md:text-xl text-gray-700 max-w-2xl">
        Our AI assistant helps you manage chores, reduce conflict, and bring harmony back to your home.
      </p>

      {/* Call to Action (CTA) Buttons Container */}
      <div className="mt-8 flex flex-col sm:flex-row gap-4">
        
        {/* Login Button */}
        <Link 
          href="/login" 
          className="bg-gray-800 text-white font-bold py-3 px-8 rounded-lg hover:bg-gray-900 transition-colors shadow-md"
        >
          Login
        </Link>

        {/* Sign Up Button */}
        <Link 
          href="/signup" 
          className="bg-white text-gray-800 font-bold py-3 px-8 rounded-lg hover:bg-gray-200 transition-colors shadow-md"
        >
          Sign Up
        </Link>

      </div>
    </main>
  );
}