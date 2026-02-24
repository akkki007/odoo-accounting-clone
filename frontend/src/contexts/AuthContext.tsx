import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import api from "@/lib/api";

interface UserInfo {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
}

interface CompanyInfo {
  code: string;
  name: string;
}

interface AuthContextType {
  user: UserInfo | null;
  company: CompanyInfo | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (
    companyCode: string,
    username: string,
    password: string
  ) => Promise<void>;
  logout: () => void;
  verifyCompany: (code: string) => Promise<boolean>;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserInfo | null>(null);
  const [company, setCompany] = useState<CompanyInfo | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const storedUser = localStorage.getItem("user");
    const storedCompany = localStorage.getItem("company");
    const token = localStorage.getItem("access_token");

    if (token && storedUser && storedCompany) {
      setUser(JSON.parse(storedUser));
      setCompany(JSON.parse(storedCompany));
    }
    setIsLoading(false);
  }, []);

  const verifyCompany = useCallback(async (code: string): Promise<boolean> => {
    try {
      const res = await api.post("/auth/verify-company/", {
        company_code: code,
      });
      return res.data.valid;
    } catch {
      return false;
    }
  }, []);

  const login = useCallback(
    async (companyCode: string, username: string, password: string) => {
      const res = await api.post("/auth/login/", {
        company_code: companyCode,
        username,
        password,
      });

      const { access, refresh, user: userData, company: companyData } =
        res.data;

      localStorage.setItem("access_token", access);
      localStorage.setItem("refresh_token", refresh);
      localStorage.setItem("user", JSON.stringify(userData));
      localStorage.setItem("company", JSON.stringify(companyData));

      setUser(userData);
      setCompany(companyData);
    },
    []
  );

  const logout = useCallback(() => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    localStorage.removeItem("user");
    localStorage.removeItem("company");
    setUser(null);
    setCompany(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        company,
        isAuthenticated: !!user,
        isLoading,
        login,
        logout,
        verifyCompany,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
