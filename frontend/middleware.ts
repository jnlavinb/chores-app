// frontend/middleware.ts
import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

/**
 * Middleware de Next.js para protección de rutas basado en autenticación.
 * 
 * Flujo de decisión:
 * 1. Si el usuario NO está autenticado e intenta acceder a una ruta protegida → redirige a /login
 * 2. Si el usuario SÍ está autenticado e intenta acceder a /login o /signup → redirige a /dashboard
 * 3. Si el usuario está en una ruta pública → permite el acceso
 */
export function middleware(request: NextRequest) {
  // Extraer el token de autenticación de las cookies
  const token = request.cookies.get('access_token')?.value;
  const { pathname } = request.nextUrl;

  // Definir rutas públicas (accesibles sin autenticación)
  const publicRoutes = ['/', '/login', '/signup'];
  const isPublicRoute = publicRoutes.includes(pathname);

  // Definir rutas protegidas (requieren autenticación)
  const protectedRoutes = ['/chat', '/dashboard'];
  const isProtectedRoute = protectedRoutes.some(route => pathname.startsWith(route));

  // CASO 1: Usuario NO autenticado intenta acceder a ruta protegida
  if (!token && isProtectedRoute) {
    const loginUrl = new URL('/login', request.url);
    
    // Guardar la URL de destino original para redirigir después del login
    loginUrl.searchParams.set('redirect', pathname);
    
    return NextResponse.redirect(loginUrl);
  }

  // CASO 2: Usuario autenticado intenta acceder a login o signup
  if (token && (pathname === '/login' || pathname === '/signup')) {
    // Redirigir al dashboard si el usuario ya está logueado
    return NextResponse.redirect(new URL('/dashboard', request.url));
  }

  // CASO 3: Permitir acceso a rutas públicas o rutas protegidas con token válido
  return NextResponse.next();
}

/**
 * Configuración del matcher para el middleware.
 * 
 * Excluye:
 * - /api/* (rutas de API internas de Next.js)
 * - /_next/static/* (archivos estáticos)
 * - /_next/image/* (optimización de imágenes)
 * - /favicon.ico (favicon del sitio)
 */
export const config = {
  matcher: [
    /*
     * Match all request paths except for the ones starting with:
     * - api (API routes)
     * - _next/static (static files)
     * - _next/image (image optimization files)
     * - favicon.ico (favicon file)
     */
    '/((?!api|_next/static|_next/image|favicon.ico).*)',
  ],
};