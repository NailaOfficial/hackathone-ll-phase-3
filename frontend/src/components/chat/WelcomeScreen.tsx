"use client";

import { Bot, Sparkles, Plus, ListTodo, CheckSquare, Lightbulb } from "lucide-react";
import { Button } from "@/components/ui/button";
import { tasksApi } from "@/lib/api"; 
import { toast } from "sonner"; 
import { useRouter } from "next/navigation";

interface WelcomeScreenProps {
  onTaskCreated?: () => void;
}

const starterActions = [
  {
    title: "Create a task",
    description: "Add a new task to my todo list",
    icon: Plus,
    type: "create_task",
  },
  {
    title: "List my tasks",
    description: "Show all my pending tasks",
    icon: ListTodo,
    type: "view_tasks", 
  },
  {
    title: "Get organized",
    description: "Productivity tips and advice",
    icon: Lightbulb,
    type: "tips", 
  },
  {
    title: "Complete tasks",
    description: "Mark tasks as completed",
    icon: CheckSquare,
    type: "complete_tasks", 
  },
];

export function WelcomeScreen({ onTaskCreated }: WelcomeScreenProps) {
  const router = useRouter(); 

  const handleActionClick = async (actionType: string) => {
    switch (actionType) {
      case "create_task":
        try {
          await tasksApi.create({
            title: "My new task",
            description: "Task created from welcome screen"
          });
          toast.success("Task created successfully!");
          if (onTaskCreated) {
            onTaskCreated();
          }
          router.refresh();
        } catch (error) {
          toast.error("Failed to create task");
          console.error("Task creation error:", error);
        }
        break;
        
      case "view_tasks":
        router.refresh();
        toast.info("Loading your tasks...");
        break;
        
      case "tips":
        toast.info("Stay organized by breaking large tasks into smaller ones!");
        break;
        
      case "complete_tasks":
        toast.info("Mark tasks as complete from your task list!");
        break;
        
      default:
        break;
    }
  };

  return (
    <div className="flex flex-col items-center justify-center h-full px-4">
      {/* Logo/Icon */}
      <div className="mb-8">
        <div className="relative">
          <div className="h-20 w-20 rounded-full bg-gradient-to-br from-primary/20 to-primary/5 flex items-center justify-center">
            <Bot className="h-10 w-10 text-primary" />
          </div>
          <div className="absolute -top-1 -right-1">
            <Sparkles className="h-6 w-6 text-primary/60" />
          </div>
        </div>
      </div>

      {/* Welcome Text */}
      <h1 className="text-2xl font-semibold mb-2 text-foreground">
        Todo Assistant
      </h1>
      <p className="text-muted-foreground text-center mb-8 max-w-md">
        Manage your tasks efficiently. Create, view, and organize your todos.
      </p>

      {/* Starter Actions Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 w-full max-w-2xl">
        {starterActions.map((item, index) => (
          <Button
            key={index}
            variant="outline"
            className="h-auto p-4 justify-start text-left flex flex-col items-start gap-1 hover:bg-accent/50 hover:border-primary/30 transition-all"
            onClick={() => handleActionClick(item.type)}
          >
            <div className="flex items-center gap-2">
              <item.icon className="h-4 w-4 text-primary" />
              <span className="font-medium text-foreground">{item.title}</span>
            </div>
            <span className="text-xs text-muted-foreground ml-6">{item.description}</span>
          </Button>
        ))}
      </div>
    </div>
  );
}