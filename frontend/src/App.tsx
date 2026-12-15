import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { ModuleProvider } from "./context/ModuleContext";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { Layout } from "./components/Layout";

// Shared pages
import { LandingPage } from "./shared/LandingPage";
import { LoginPage } from "./shared/LoginPage";
import { RegisterPage } from "./shared/RegisterPage";
import { OnboardingPage } from "./shared/OnboardingPage";
import { UnifiedDashboard } from "./shared/UnifiedDashboard";
import { ProfilePage } from "./shared/ProfilePage";
import { AssistantPage } from "./shared/AssistantPage";
import { NotificationsPage } from "./shared/NotificationsPage";
import { PrivacySettingsPage } from "./shared/PrivacySettingsPage";
import { AccountSettingsPage } from "./shared/AccountSettingsPage";
import { AdminAuditPage } from "./shared/AdminAuditPage";

// Sports pages
import { SportsDashboard } from "./sports/SportsDashboard";
import { ExerciseLibraryPage } from "./sports/ExerciseLibraryPage";
import { ExerciseDetailPage } from "./sports/ExerciseDetailPage";
import { SportsAssessmentStudio } from "./sports/SportsAssessmentStudio";
import { SportsSessionResultPage } from "./sports/SportsSessionResultPage";
import { MovementHistoryPage } from "./sports/MovementHistoryPage";
import { ProgressAnalyticsPage } from "./sports/ProgressAnalyticsPage";
import { PhysioDashboardPage } from "./sports/PhysioDashboardPage";
import { PhysioSessionReviewPage } from "./sports/PhysioSessionReviewPage";

// Infant pages
import { ParentDashboardPage } from "./infant/ParentDashboardPage";
import { InfantProfilePage } from "./infant/InfantProfilePage";
import { DevelopmentalRecordsPage } from "./infant/DevelopmentalRecordsPage";
import { GrowthTrackingPage } from "./infant/GrowthTrackingPage";
import { InfantCameraStudio } from "./infant/InfantCameraStudio";
import { MovementObservationsPage } from "./infant/MovementObservationsPage";
import { ScreeningReportPage } from "./infant/ScreeningReportPage";
import { LongitudinalHistoryPage } from "./infant/LongitudinalHistoryPage";
import { ClinicianDashboardPage } from "./infant/ClinicianDashboardPage";
import { ClinicalReviewPage } from "./infant/ClinicalReviewPage";
import { ReferralsPage } from "./infant/ReferralsPage";
import { FollowupsPage } from "./infant/FollowupsPage";
import { ConsentManagementPage } from "./infant/ConsentManagementPage";

const Shell: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <Layout>{children}</Layout>
);

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ModuleProvider>
          <Routes>
            {/* Public routes */}
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            {/* Onboarding */}
            <Route
              path="/onboarding"
              element={
                <ProtectedRoute>
                  <OnboardingPage />
                </ProtectedRoute>
              }
            />

            {/* Shared authenticated routes */}
            <Route path="/dashboard" element={<ProtectedRoute><Shell><UnifiedDashboard /></Shell></ProtectedRoute>} />
            <Route path="/profile" element={<ProtectedRoute><Shell><ProfilePage /></Shell></ProtectedRoute>} />
            <Route path="/assistant" element={<ProtectedRoute><Shell><AssistantPage /></Shell></ProtectedRoute>} />
            <Route path="/notifications" element={<ProtectedRoute><Shell><NotificationsPage /></Shell></ProtectedRoute>} />
            <Route path="/privacy" element={<ProtectedRoute><Shell><PrivacySettingsPage /></Shell></ProtectedRoute>} />
            <Route path="/account" element={<ProtectedRoute><Shell><AccountSettingsPage /></Shell></ProtectedRoute>} />
            <Route path="/admin/audit" element={<ProtectedRoute allowedRoles={["admin"]}><Shell><AdminAuditPage /></Shell></ProtectedRoute>} />

            {/* Sports module routes */}
            <Route path="/sports" element={<ProtectedRoute allowedRoles={["sports_user", "admin"]}><Shell><SportsDashboard /></Shell></ProtectedRoute>} />
            <Route path="/sports/exercises" element={<ProtectedRoute allowedRoles={["sports_user", "sports_physio", "admin"]}><Shell><ExerciseLibraryPage /></Shell></ProtectedRoute>} />
            <Route path="/sports/exercises/:slug" element={<ProtectedRoute allowedRoles={["sports_user", "sports_physio", "admin"]}><Shell><ExerciseDetailPage /></Shell></ProtectedRoute>} />
            <Route path="/sports/assess/:slug" element={<ProtectedRoute allowedRoles={["sports_user", "admin"]}><Shell><SportsAssessmentStudio /></Shell></ProtectedRoute>} />
            <Route path="/sports/assess/:slug/setup" element={<ProtectedRoute allowedRoles={["sports_user", "admin"]}><Shell><SportsAssessmentStudio /></Shell></ProtectedRoute>} />
            <Route path="/sports/assess/:slug/live" element={<ProtectedRoute allowedRoles={["sports_user", "admin"]}><Shell><SportsAssessmentStudio /></Shell></ProtectedRoute>} />
            <Route path="/sports/assess/:slug/review" element={<ProtectedRoute allowedRoles={["sports_user", "admin"]}><Shell><SportsAssessmentStudio /></Shell></ProtectedRoute>} />
            <Route path="/sports/sessions/:id" element={<ProtectedRoute allowedRoles={["sports_user", "sports_physio", "admin"]}><Shell><SportsSessionResultPage /></Shell></ProtectedRoute>} />
            <Route path="/sports/sessions/:id/feedback" element={<ProtectedRoute allowedRoles={["sports_user", "sports_physio", "admin"]}><Shell><SportsSessionResultPage /></Shell></ProtectedRoute>} />
            <Route path="/sports/history" element={<ProtectedRoute allowedRoles={["sports_user", "admin"]}><Shell><MovementHistoryPage /></Shell></ProtectedRoute>} />
            <Route path="/sports/analytics" element={<ProtectedRoute allowedRoles={["sports_user", "admin"]}><Shell><ProgressAnalyticsPage /></Shell></ProtectedRoute>} />
            <Route path="/sports/physio" element={<ProtectedRoute allowedRoles={["sports_physio", "admin"]}><Shell><PhysioDashboardPage /></Shell></ProtectedRoute>} />
            <Route path="/sports/physio/review/:id" element={<ProtectedRoute allowedRoles={["sports_physio", "admin"]}><Shell><PhysioSessionReviewPage /></Shell></ProtectedRoute>} />

            {/* Infant module routes */}
            <Route path="/infant" element={<ProtectedRoute allowedRoles={["parent", "admin"]}><Shell><ParentDashboardPage /></Shell></ProtectedRoute>} />
            <Route path="/infant/profiles" element={<ProtectedRoute allowedRoles={["parent", "admin"]}><Shell><InfantProfilePage /></Shell></ProtectedRoute>} />
            <Route path="/infant/profiles/:id" element={<ProtectedRoute allowedRoles={["parent", "infant_clinician", "admin"]}><Shell><InfantProfilePage /></Shell></ProtectedRoute>} />
            <Route path="/infant/:id/development" element={<ProtectedRoute allowedRoles={["parent", "infant_clinician", "admin"]}><Shell><DevelopmentalRecordsPage /></Shell></ProtectedRoute>} />
            <Route path="/infant/:id/growth" element={<ProtectedRoute allowedRoles={["parent", "infant_clinician", "admin"]}><Shell><GrowthTrackingPage /></Shell></ProtectedRoute>} />
            <Route path="/infant/:id/camera" element={<ProtectedRoute allowedRoles={["parent", "admin"]}><Shell><InfantCameraStudio /></Shell></ProtectedRoute>} />
            <Route path="/infant/:id/observations" element={<ProtectedRoute allowedRoles={["parent", "infant_clinician", "admin"]}><Shell><MovementObservationsPage /></Shell></ProtectedRoute>} />
            <Route path="/infant/:id/screening" element={<ProtectedRoute allowedRoles={["parent", "infant_clinician", "admin"]}><Shell><ScreeningReportPage /></Shell></ProtectedRoute>} />
            <Route path="/infant/:id/history" element={<ProtectedRoute allowedRoles={["parent", "infant_clinician", "admin"]}><Shell><LongitudinalHistoryPage /></Shell></ProtectedRoute>} />
            <Route path="/infant/clinician" element={<ProtectedRoute allowedRoles={["infant_clinician", "admin"]}><Shell><ClinicianDashboardPage /></Shell></ProtectedRoute>} />
            <Route path="/infant/clinician/review/:id" element={<ProtectedRoute allowedRoles={["infant_clinician", "admin"]}><Shell><ClinicalReviewPage /></Shell></ProtectedRoute>} />
            <Route path="/infant/referrals" element={<ProtectedRoute allowedRoles={["parent", "infant_clinician", "admin"]}><Shell><ReferralsPage /></Shell></ProtectedRoute>} />
            <Route path="/infant/:id/referrals" element={<ProtectedRoute allowedRoles={["parent", "infant_clinician", "admin"]}><Shell><ReferralsPage /></Shell></ProtectedRoute>} />
            <Route path="/infant/followups" element={<ProtectedRoute allowedRoles={["parent", "infant_clinician", "admin"]}><Shell><FollowupsPage /></Shell></ProtectedRoute>} />
            <Route path="/infant/:id/followups" element={<ProtectedRoute allowedRoles={["parent", "infant_clinician", "admin"]}><Shell><FollowupsPage /></Shell></ProtectedRoute>} />
            <Route path="/infant/:id/consent" element={<ProtectedRoute allowedRoles={["parent", "admin"]}><Shell><ConsentManagementPage /></Shell></ProtectedRoute>} />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </ModuleProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
