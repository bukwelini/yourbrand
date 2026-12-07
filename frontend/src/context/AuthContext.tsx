import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import type { User } from "../types/business";
import {
  getCurrentUser,
  loginUser,
  registerUser,
} from "../services/auth";

const SESSION_KEY = "yourbrand.auth";

interface StoredSession {
  token: string;
  expiresAt: number;
}

interface AuthContextValue {
  user: User | null;
  accessToken: string | null;
  loading: boolean;
  signIn: (email: string, password: string) => Promise<User>;
  register: (
    fullName: string,
    email: string,
    password: string,
    role: "customer" | "business_owner",
  ) => Promise<User>;
  signOut: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

function readStoredValue(key: string): string | null {
  try {
    return sessionStorage.getItem(key);
  } catch {
    return null;
  }
}

function writeStoredValue(key: string, value: string): void {
  try {
    sessionStorage.setItem(key, value);
  } catch {
    // Ignore storage failures (private mode, quota) so the app still renders.
  }
}

function clearStoredValue(key: string): void {
  try {
    sessionStorage.removeItem(key);
  } catch {
    // Ignore storage failures.
  }
}

function readStoredSession(): StoredSession | null {
  const stored = readStoredValue(SESSION_KEY);
  if (!stored) return null;
  try {
    const session = JSON.parse(stored) as StoredSession;
    if (
      typeof session.token !== "string" ||
      typeof session.expiresAt !== "number" ||
      session.expiresAt <= Date.now()
    ) {
      clearStoredValue(SESSION_KEY);
      return null;
    }
    return session;
  } catch {
    clearStoredValue(SESSION_KEY);
    return null;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<StoredSession | null>(
    readStoredSession,
  );
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(Boolean(session));

  useEffect(() => {
    if (!session) {
      setLoading(false);
      return;
    }
    let active = true;
    getCurrentUser(session.token)
      .then((currentUser) => {
        if (active) setUser(currentUser);
      })
      .catch(() => {
        if (active) {
          clearStoredValue(SESSION_KEY);
          setSession(null);
          setUser(null);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [session]);

  function applyAuth(token: string, expiresIn: number, authenticatedUser: User) {
    const newSession = {
      token,
      expiresAt: Date.now() + expiresIn * 1000,
    };
    writeStoredValue(SESSION_KEY, JSON.stringify(newSession));
    setSession(newSession);
    setUser(authenticatedUser);
  }

  async function signIn(email: string, password: string): Promise<User> {
    const auth = await loginUser(email, password);
    applyAuth(auth.access_token, auth.expires_in, auth.user);
    return auth.user;
  }

  async function register(
    fullName: string,
    email: string,
    password: string,
    role: "customer" | "business_owner",
  ): Promise<User> {
    const auth = await registerUser(fullName, email, password, role);
    applyAuth(auth.access_token, auth.expires_in, auth.user);
    return auth.user;
  }

  function signOut() {
    clearStoredValue(SESSION_KEY);
    setSession(null);
    setUser(null);
  }

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      accessToken: session?.token ?? null,
      loading,
      signIn,
      register,
      signOut,
    }),
    [user, session, loading],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within AuthProvider.");
  }
  return context;
}
