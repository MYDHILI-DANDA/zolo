import React from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Baby,
  Camera,
  CheckCircle2,
  Cpu,
  Lock,
  Mail,
  ShieldCheck,
  Stethoscope,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

export const LandingPage: React.FC = () => {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-[#F7F6F3] text-[#181A1F]">
      {/* Header */}
      <header className="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-[#E5E2DC]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-lg bg-[#EA580C] flex items-center justify-center font-bold text-white">
              M
            </div>
            <div>
              <span className="font-bold text-lg tracking-tight">MOVEWISE</span>
            </div>
          </div>
          <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-[#4B505A]">
            <a href="#sports" className="hover:text-[#181A1F]">Sports Analysis</a>
            <a href="#infant" className="hover:text-[#181A1F]">Infant Monitoring</a>
            <a href="#how-it-works" className="hover:text-[#181A1F]">How It Works</a>
            <a href="#technology" className="hover:text-[#181A1F]">Technology</a>
            <a href="#security" className="hover:text-[#181A1F]">Privacy & Security</a>
            <a href="#contact" className="hover:text-[#181A1F]">Support</a>
          </nav>
          <div className="flex items-center gap-3">
            {user ? (
              <Link to="/dashboard" className="mw-btn-primary">
                Open Dashboard <ArrowRight className="w-4 h-4" />
              </Link>
            ) : (
              <>
                <Link to="/login" className="mw-btn-secondary">
                  Sign in
                </Link>
                <Link to="/register" className="mw-btn-primary">
                  Get Started
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="bg-[#181A1F] text-white py-20 px-4">
        <div className="max-w-7xl mx-auto grid lg:grid-cols-2 gap-12 items-center">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full bg-[#242830] border border-[#343942] px-3 py-1 text-xs font-medium text-[#F97316]">
              Unified Movement Intelligence Platform
            </span>
            <h1 className="mt-5 text-4xl sm:text-5xl font-bold tracking-tight leading-tight">
              Understand Movement. Identify Concerns. Improve with Intelligence.
            </h1>
            <p className="mt-5 text-base sm:text-lg text-gray-300 leading-relaxed">
              MOVEWISE combines real-time browser pose estimation, biomechanical feedback, and
              clinician-supervised longitudinal infant monitoring inside one privacy-first web
              platform—with strictly separated data, workflows, and permissions.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/register" className="mw-btn-primary px-6 py-3 text-base">
                Create Account
              </Link>
              <Link
                to="/login"
                className="inline-flex items-center gap-2 rounded-lg border border-gray-600 px-6 py-3 text-base font-medium text-white hover:bg-[#242830]"
              >
                Explore Demo Accounts
              </Link>
            </div>
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            <div className="rounded-2xl bg-[#242830] border border-[#343942] p-6">
              <Activity className="w-8 h-8 text-[#F97316]" />
              <h3 className="mt-4 font-semibold text-lg">Module A: Sports Movement</h3>
              <p className="mt-2 text-sm text-gray-300">
                Live Squat, Lunge, and Push-up pose tracking, quality gating, and physiotherapist
                review sharing.
              </p>
            </div>
            <div className="rounded-2xl bg-[#242830] border border-[#343942] p-6">
              <Baby className="w-8 h-8 text-[#F97316]" />
              <h3 className="mt-4 font-semibold text-lg">Module B: Infant Development</h3>
              <p className="mt-2 text-sm text-gray-300">
                Corrected-age milestones, growth curves, suitability-gated limb observation, and
                explainable screening support.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Sports & Infant Sections */}
      <section id="sports" className="py-16 px-4 max-w-7xl mx-auto">
        <div className="grid lg:grid-cols-2 gap-8">
          <div className="mw-card p-8">
            <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#EA580C]">
              <Activity className="w-4 h-4" /> Module A
            </div>
            <h2 className="mt-2 text-2xl font-bold">Sports Movement Analysis</h2>
            <p className="mt-3 text-sm text-[#4B505A] leading-relaxed">
              Built for students, athletes, gym-goers, and sports physiotherapists. Uses real
              browser MediaDevices camera capture and MediaPipe Pose Landmarker to evaluate Squat,
              Lunge, and Push-up mechanics with explicit visibility and lighting quality checks.
            </p>
            <ul className="mt-5 space-y-2 text-sm text-[#343942]">
              <li className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#EA580C]" /> Exercise-specific geometry &
                symmetry metrics
              </li>
              <li className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#EA580C]" /> Rejects low-quality or occluded
                clips honestly
              </li>
              <li className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#EA580C]" /> Permission-gated sharing with
                sports physiotherapists
              </li>
            </ul>
          </div>

          <div id="infant" className="mw-card p-8">
            <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#EA580C]">
              <Baby className="w-4 h-4" /> Module B
            </div>
            <h2 className="mt-2 text-2xl font-bold">Infant Development Monitoring</h2>
            <p className="mt-3 text-sm text-[#4B505A] leading-relaxed">
              Designed for parents, paediatricians, and paediatric neurologists. Maintains strict
              parental consent, corrected age for preterm infants, longitudinal growth/milestone logs,
              and non-diagnostic early-risk screening flags.
            </p>
            <ul className="mt-5 space-y-2 text-sm text-[#343942]">
              <li className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#EA580C]" /> Suitability-gated pose analysis
                (returns inconclusive when unreliable)
              </li>
              <li className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#EA580C]" /> Never diagnoses CP or invents
                probability scores
              </li>
              <li className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#EA580C]" /> Clinician review, referrals,
                and follow-up tracking
              </li>
            </ul>
          </div>
        </div>
      </section>

      {/* How it works & Technology */}
      <section id="how-it-works" className="py-12 px-4 bg-white border-y border-[#E5E2DC]">
        <div className="max-w-7xl mx-auto">
          <h2 className="text-2xl font-bold">How It Works</h2>
          <div className="mt-6 grid sm:grid-cols-3 gap-6">
            <div className="p-5 rounded-xl bg-[#F7F6F3]">
              <Camera className="w-6 h-6 text-[#EA580C]" />
              <h3 className="mt-3 font-semibold">1. Capture Locally</h3>
              <p className="mt-1.5 text-sm text-[#5C616B]">
                Live camera frames are processed in your browser using MediaPipe Pose Landmarker.
                Raw videos are never retained by default.
              </p>
            </div>
            <div className="p-5 rounded-xl bg-[#F7F6F3]" id="technology">
              <Cpu className="w-6 h-6 text-[#EA580C]" />
              <h3 className="mt-3 font-semibold">2. Transparent Analysis</h3>
              <p className="mt-1.5 text-sm text-[#5C616B]">
                Quality gates check lighting and landmark visibility before computing explainable
                measurements and longitudinal trends.
              </p>
            </div>
            <div className="p-5 rounded-xl bg-[#F7F6F3]">
              <Stethoscope className="w-6 h-6 text-[#EA580C]" />
              <h3 className="mt-3 font-semibold">3. Professional Collaboration</h3>
              <p className="mt-1.5 text-sm text-[#5C616B]">
                Share selected sessions or authorized infant records with physiotherapists or
                paediatric clinicians under explicit permission.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Privacy & Security + Support */}
      <section id="security" className="py-16 px-4 max-w-7xl mx-auto grid md:grid-cols-2 gap-8">
        <div className="mw-card p-8">
          <div className="flex items-center gap-2 font-semibold text-lg">
            <ShieldCheck className="w-5 h-5 text-[#EA580C]" /> Privacy, Security & Clinical Ethics
          </div>
          <p className="mt-3 text-sm text-[#4B505A] leading-relaxed">
            MOVEWISE enforces role-based access control, bcrypt password hashing, JWT token
            invalidation, audit logging, and strict ownership checks. Sports and infant data remain
            isolated across database tables, API endpoints, and AI Assistant contexts.
          </p>
          <div className="mt-4 flex items-center gap-2 text-xs text-[#6A6F78]">
            <Lock className="w-4 h-4" /> Explicit parental consent required prior to any infant
            recording or sharing.
          </div>
        </div>

        <div id="contact" className="mw-card p-8">
          <div className="flex items-center gap-2 font-semibold text-lg">
            <Mail className="w-5 h-5 text-[#EA580C]" /> Contact & Support
          </div>
          <p className="mt-3 text-sm text-[#4B505A]">
            Questions about clinical workflows, research partnerships, or local deployment? Explore
            the built-in documentation or sign in using the synthetic demo accounts.
          </p>
          <div className="mt-5 flex flex-wrap gap-3">
            <Link to="/login" className="mw-btn-primary">
              Sign In to Platform
            </Link>
            <Link to="/register" className="mw-btn-secondary">
              Register New Account
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
};
