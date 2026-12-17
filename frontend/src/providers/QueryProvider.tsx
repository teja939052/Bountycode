import { QueryClientProvider } from "@tanstack/react-query";
import { lazy, Suspense, useEffect, useRef, type ReactNode } from "react";
const ReactQueryDevtools=import.meta.env.DEV?lazy(()=>import("@tanstack/react-query-devtools").then(m=>({default:m.ReactQueryDevtools}))):null;
import { queryClient } from "../services/queryClient";
import useAuthStore from "../store/authStore";

export function QueryProvider({ children }: { children: ReactNode }) {
  const userId = useAuthStore((s) => s.user?.id);
  const previous=useRef(userId);

  // Clear cache on logout so user data doesn't leak between accounts
  useEffect(() => {
    if(previous.current!==userId||!userId)queryClient.clear();
    previous.current=userId;
  }, [userId]);

  return (
    <QueryClientProvider key={userId??"anonymous"} client={queryClient}>
      {children}
      {ReactQueryDevtools && <Suspense fallback={null}><ReactQueryDevtools initialIsOpen={false}/></Suspense>}
    </QueryClientProvider>
  );
}