// frontend/app/chat/page.tsx
"use client";

import { useState, useRef, useEffect, FormEvent } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { User, Family } from '../models/family';
import { Chore } from '../models/chore';
import { getFamily, updateFamilyDescription, addFamilyMembers, getTodayBriefing, updateChoreStatus, createChore, getChores } from '../services/api';

interface Message {
  text: string;
  sender: 'agent' | 'user';
}

export default function ChatPage() {
  const router = useRouter();
  const [isLoading, setIsLoading] = useState(true);
  const [currentUser, setCurrentUser] = useState<User | null>(null);
  const [family, setFamily] = useState<Family | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [onboardingStep, setOnboardingStep] = useState<'description' | 'members' | 'done'>('done');
  const [pendingChores, setPendingChores] = useState<Chore[]>([]);
  const chatEndRef = useRef<HTMLDivElement>(null);

  const fetchCurrentUser = async (token: string) => {
    try {
      const response = await fetch('http://localhost:8000/users/me/', {
        headers: { 'Authorization': `Bearer ${token}` },
      });
      if (!response.ok) throw new Error('Failed to fetch user');
      const userData: User = await response.json();
      setCurrentUser(userData);
      return userData;
    } catch (error) {
      console.error(error);
      localStorage.removeItem('accessToken');
      router.push('/login');
      return null;
    }
  };

  useEffect(() => {
    const token = localStorage.getItem('accessToken');
    if (!token) {
      router.push('/login');
      return;
    }

    const initialize = async () => {
      setIsLoading(true);
      const user = await fetchCurrentUser(token);
      if (user) {
        try {
          const familyData = await getFamily(user.family_id, token);
          setFamily(familyData);

          // Fetch all chores and filter for pending ones to manage completions
          const allChores = await getChores(token);
          setPendingChores(allChores.filter(c => c.status === 'pending'));

          // Fetch today's briefings separately just for the welcome message
          const todayChores = await getTodayBriefing(token);

          if (!familyData.description) {
            setMessages([
              { text: `Welcome, ${user.name}! I'm your personal assistant. To get started, could you briefly describe your home?`, sender: 'agent' }
            ]);
            setOnboardingStep('description');
          } else if (todayChores.length > 0) {
            const choreText = todayChores.map(c => `- ${c.description}`).join('\n');
            setMessages([
              { text: `Good morning, ${user.name}! Here are your main tasks for today:\n${choreText}`, sender: 'agent' }
            ]);
          } else {
            setMessages([
              { text: 'Hello! How can we organize your home today?', sender: 'agent' }
            ]);
          }
        } catch (error) {
          console.error(error);
        }
      }
      setIsLoading(false);
    };
    initialize();
  }, [router]);

  useEffect(() => {
    if (!isLoading) {
      chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isLoading]);

  const handleSendMessage = async (event: FormEvent) => {
    event.preventDefault();
    if (inputValue.trim() === '' || !currentUser || !family) return;

    const userMessage: Message = { text: inputValue, sender: 'user' };
    setMessages(prevMessages => [...prevMessages, userMessage]);
    
    const currentInput = inputValue;
    const lowercasedInput = currentInput.toLowerCase();
    setInputValue('');

    const token = localStorage.getItem('accessToken');
    if (!token) return;

    // Step 1: Check for Onboarding first
    if (onboardingStep === 'description') {
      try {
        const updatedFamily = await updateFamilyDescription(family.id, currentInput, token);
        setFamily(updatedFamily);
        const agentMessage: Message = { 
          text: "Great, thank you! I've saved that. Now, who are the members of your family? (You can list them separated by commas)", 
          sender: 'agent' 
        };
        setMessages(prevMessages => [...prevMessages, agentMessage]);
        setOnboardingStep('members');
      } catch (error) {
        console.error(error);
        const errorMessage: Message = { text: "Sorry, I had trouble saving that. Please try again.", sender: 'agent' };
        setMessages(prevMessages => [...prevMessages, errorMessage]);
      }
      return;
    }

    if (onboardingStep === 'members') {
      const memberNames = currentInput.split(',').map((name: string) => name.trim()).filter((name: string) => name);
      const members = memberNames.map((name: string) => ({ name }));
      try {
        await addFamilyMembers(family.id, members, token);
        const agentMessage: Message = { 
          text: "Perfect! I've added everyone. Now you can start assigning chores. How can I help you today?", 
          sender: 'agent' 
        };
        setMessages(prevMessages => [...prevMessages, agentMessage]);
        setOnboardingStep('done');
      } catch (error) {
        console.error(error);
        const errorMessage: Message = { text: "Sorry, I had trouble adding your family members. Please try again.", sender: 'agent' };
        setMessages(prevMessages => [...prevMessages, errorMessage]);
      }
      return;
    }

    // Step 2: Check for Chore Completion
    const completionKeywords = ['done', 'finished', 'completed', 'i did'];
    let choreToComplete: Chore | undefined = undefined;

    
    // Find the chore where its description closely matches the user's input
    if (pendingChores.length > 0) {
        choreToComplete = pendingChores.find(chore => 
            lowercasedInput.includes(chore.description.toLowerCase())
        );
    }
    
    // If no direct match, check for keywords combined with the main word of a chore
    if (!choreToComplete && pendingChores.length > 0 && completionKeywords.some((keyword: string) => lowercasedInput.includes(keyword))) {
        choreToComplete = pendingChores.find(chore => {
            const significantWords = chore.description.toLowerCase().split(' ');
            return significantWords.some(word => word.length > 3 && lowercasedInput.includes(word));
        });
    }

    if (choreToComplete) {
      try {
        await updateChoreStatus(choreToComplete.id, 'completed', token);
        // Remove the completed chore from the local state
        setPendingChores(prev => prev.filter(c => c.id !== choreToComplete!.id));
        const agentMessage: Message = { text: "Great! I've checked it off the list.", sender: 'agent' };
        setMessages(prevMessages => [...prevMessages, agentMessage]);
      } catch (error) {
        console.error(error);
        const errorMessage: Message = { text: "Sorry, I couldn't update that chore. Please try again.", sender: 'agent' };
        setMessages(prevMessages => [...prevMessages, errorMessage]);
      }
      return;
    }

  // Step 3: Check for Chore Creation
    const addChoreKeywords = ['add chore', 'new task', 'add to list', 'remind me to'];
    if (addChoreKeywords.some(keyword => lowercasedInput.startsWith(keyword))) {
      const description = currentInput.replace(new RegExp(addChoreKeywords.join('|'), 'i'), '').trim();
      
      if (description) {
        try {
          const newChore = await createChore({ description }, token);
          // Add the new chore to the local pendingChores state
          setPendingChores(prev => [...prev, newChore]);
          const agentMessage: Message = { text: `Okay, I've added "${description}" to the list.`, sender: 'agent' };
          setMessages(prevMessages => [...prevMessages, agentMessage]);
        } catch (error) {
          console.error(error);
          const errorMessage: Message = { text: "Sorry, I couldn't add that chore. Please try again.", sender: 'agent' };
          setMessages(prevMessages => [...prevMessages, errorMessage]);
        }
        return;
      }
    }

    // Step 4: Check for Status Query
    const statusKeywords = ["what's left for today?", "what are my chores?", "show my tasks"];
    if (statusKeywords.some(keyword => lowercasedInput.includes(keyword))) {
      try {
        const chores = await getChores(token);
        // Update local state with the latest from the server
        setPendingChores(chores.filter(c => c.status === 'pending')); 
        let agentMessageText = "Here are your current chores:\n";
        if (chores.length > 0) {
          agentMessageText += chores.map(c => `- ${c.description} (${c.status})`).join('\n');
        } else {
          agentMessageText = "You have no chores at the moment.";
        }
        const agentMessage: Message = { text: agentMessageText, sender: 'agent' };
        setMessages(prevMessages => [...prevMessages, agentMessage]);
      } catch (error) {
        console.error(error);
        const errorMessage: Message = { text: "Sorry, I couldn't retrieve your chores. Please try again.", sender: 'agent' };
        setMessages(prevMessages => [...prevMessages, errorMessage]);
      }
      return;
    }


    // Step 5: Fallback for regular messages
    console.log("Regular message sent:", currentInput);
    const agentMessage: Message = { text: "I've received your message. The full chat logic is still being built.", sender: 'agent' };
    setMessages(prevMessages => [...prevMessages, agentMessage]);
  };

  const handleLogout = () => {
    localStorage.removeItem('accessToken');
    router.push('/');
  };

  if (isLoading) {
    return <p className="text-center p-8">Loading...</p>;
  }

  return (
    <div className="flex flex-col h-full bg-white">
      <header className="flex items-center justify-between p-4 bg-yellow-400 text-gray-800">
        <Link href="/" className="text-xl font-bold">LOGO</Link>
        <div className="flex items-center gap-4">
          <span className="font-medium">Welcome, {currentUser?.name}!</span>
          <button 
            onClick={handleLogout}
            className="flex items-center gap-2 px-4 py-2 rounded-md hover:bg-yellow-500 transition-colors"
          >
            <span>Logout</span>
          </button>
        </div>
      </header>
      
      <main className="flex-grow p-6 overflow-y-auto">
        <div className="flex flex-col gap-4">
          {messages.map((msg, index) => (
            <div key={index} className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
              <p className={`max-w-xs md:max-w-md lg:max-w-lg px-4 py-2 rounded-2xl break-words whitespace-pre-wrap ${
                  msg.sender === 'user'
                    ? 'bg-blue-500 text-white'
                    : 'bg-gray-200 text-gray-800'
                }`}
              >
                {msg.text}
              </p>
            </div>
          ))}
          <div ref={chatEndRef} />
        </div>
      </main>

      <div className="p-4 bg-white border-t border-gray-200">
        <form className="flex gap-4" onSubmit={handleSendMessage}>
          <input
            type="text"
            className="flex-grow px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-yellow-500"
            placeholder="Type your message..."
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
          />
          <button
            type="submit"
            className="bg-gray-800 text-white font-bold px-6 py-2 rounded-full hover:bg-gray-900 transition-colors"
          >
            Send
          </button>
        </form>
      </div>
    </div>
  );
}