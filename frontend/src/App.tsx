import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "@/contexts/AuthContext";
import { AppShell } from "@/components/AppShell";
import { AuthLayout } from "@/components/AuthLayout";
import LoginPage from "@/pages/auth/Login";
import RegisterPage from "@/pages/auth/Register";
import ForgotPasswordPage from "@/pages/auth/ForgotPassword";
import ResetPasswordPage from "@/pages/auth/ResetPassword";
import VerifyEmailPage from "@/pages/auth/VerifyEmail";
import DashboardPage from "@/pages/Dashboard";
import PortfolioPage from "@/pages/Portfolio";
import NewsPage from "@/pages/News";
import IposPage from "@/pages/Ipos";
import AlertsPage from "@/pages/Alerts";
import ProfilePage from "@/pages/Profile";
import BrokersPage from "@/pages/settings/Brokers";
import BrokerHelpPage from "@/pages/settings/BrokerHelp";
import NotificationsPage from "@/pages/settings/Notifications";
import TelegramPage from "@/pages/settings/Telegram";
import ApiKeysPage from "@/pages/settings/ApiKeys";
import TermsPage from "@/pages/legal/Terms";
import PrivacyPage from "@/pages/legal/Privacy";
import { Loader2 } from "lucide-react";

function ProtectedRoutes() {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-primary" />
      </div>
    );
  }
  if (!user) return <Navigate to="/auth/login" replace />;
  return <AppShell />;
}

function PublicOnlyRoutes() {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-primary" />
      </div>
    );
  }
  if (user) return <Navigate to="/" replace />;
  return <AuthLayout />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/auth" element={<PublicOnlyRoutes />}>
        <Route path="login" element={<LoginPage />} />
        <Route path="register" element={<RegisterPage />} />
        <Route path="forgot-password" element={<ForgotPasswordPage />} />
        <Route path="reset-password" element={<ResetPasswordPage />} />
        <Route path="verify-email" element={<VerifyEmailPage />} />
      </Route>

      <Route path="/legal" element={<AuthLayout />}>
        <Route path="terms" element={<TermsPage />} />
        <Route path="privacy" element={<PrivacyPage />} />
      </Route>

      <Route path="/" element={<ProtectedRoutes />}>
        <Route index element={<DashboardPage />} />
        <Route path="portfolio" element={<PortfolioPage />} />
        <Route path="news" element={<NewsPage />} />
        <Route path="ipos" element={<IposPage />} />
        <Route path="alerts" element={<AlertsPage />} />
        <Route path="profile" element={<ProfilePage />} />
        <Route path="settings/brokers" element={<BrokersPage />} />
        <Route path="settings/help" element={<BrokerHelpPage />} />
        <Route path="settings/notifications" element={<NotificationsPage />} />
        <Route path="settings/telegram" element={<TelegramPage />} />
        <Route path="settings/api-keys" element={<ApiKeysPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
