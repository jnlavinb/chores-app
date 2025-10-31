// frontend/app/dashboard/page.tsx
"use client";

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { getCurrentUser, getTodayTasks } from '../services/api';
import { Task } from '@/types/task';
import { User } from '../models/family';
import TodayTasksList from '../components/dashboard/TodayTasksList';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { AlertCircle, Loader2, CalendarClock } from 'lucide-react';

export default function DashboardPage() {
  const [currentUser, setCurrentUser] = useState<User | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const router = useRouter();

  useEffect(() => {
    const initializeDashboard = async () => {
      try {
        // Verificar autenticación
        const user = await getCurrentUser();
        
        if (!user) {
          router.push('/login');
          return;
        }

        setCurrentUser(user);

        // Cargar tareas del día
        const todayTasks = await getTodayTasks();
        
        if (todayTasks === null) {
          setError('Failed to load tasks. Please try again.');
          setIsLoading(false);
          return;
        }

        setTasks(todayTasks);
        setIsLoading(false);
      } catch (err) {
        console.error('Dashboard initialization error:', err);
        setError('An unexpected error occurred. Please refresh the page.');
        setIsLoading(false);
      }
    };

    initializeDashboard();
  }, [router]);

  // Estado de carga
  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center h-full bg-gray-50">
        <Loader2 className="h-12 w-12 animate-spin text-primary mb-4" />
        <p className="text-gray-600 text-lg">Loading your tasks...</p>
      </div>
    );
  }

  // Estado de error
  if (error) {
    return (
      <div className="flex flex-col items-center justify-center h-full bg-gray-50 p-4">
        <Alert variant="destructive" className="max-w-md">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Error</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      </div>
    );
  }

  // 🆕 HU-43: Verificar si debe mostrar banner de planificación
  const shouldShowPlanningBanner = currentUser && !currentUser.weekly_planning_completed;

  // Contenido principal
  return (
    <div className="h-full bg-gray-50 overflow-auto">
      <div className="max-w-4xl mx-auto px-4 py-8">
        <header className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            Good {new Date().getHours() < 12 ? 'morning' : 'afternoon'}, {currentUser?.name}!
          </h1>
          <p className="text-gray-600">
            Here are your tasks for today, {new Date().toLocaleDateString('en-US', { 
              weekday: 'long', 
              month: 'long', 
              day: 'numeric' 
            })}
          </p>
        </header>

        {/* 🆕 HU-43: Banner de Planificación Pendiente (Inline) */}
        {shouldShowPlanningBanner && (
          <Alert className="mb-6 border-[#0A3D62] bg-blue-50">
            <CalendarClock className="h-5 w-5 text-[#0A3D62]" />
            <AlertTitle className="text-[#0A3D62] font-semibold">
              📅 Weekly Planning Pending
            </AlertTitle>
            <AlertDescription className="flex items-center justify-between mt-2">
              <p className="text-gray-700 flex-1">
                Ready to organize your recurring tasks for this week? Start the planning process in the chat.
              </p>
              <Link href="/chat">
                <Button 
                  size="sm"
                  className="bg-[#0A3D62] hover:bg-[#083049] text-white ml-4"
                >
                  Go to Chat
                </Button>
              </Link>
            </AlertDescription>
          </Alert>
        )}

        <main>
          <TodayTasksList tasks={tasks} />
        </main>
      </div>
    </div>
  );
}