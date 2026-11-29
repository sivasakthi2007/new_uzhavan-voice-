import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, PhoneCall } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import ButtonPhoneSimulator from '../../components/ivr/ButtonPhoneSimulator';

export default function ButtonPhoneSimulatorPage() {
  const { user, lang } = useAuth();

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link
            to="/farmer/support"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-uzhavan-primary hover:underline mb-1"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            <span>{lang === 'ta' ? 'உதவி பக்கத்திற்குத் திரும்ப' : 'Back to Support Network'}</span>
          </Link>
          <h1 className="text-xl font-semibold text-uzhavan-text flex items-center gap-2">
            <PhoneCall className="h-5 w-5 text-uzhavan-primary shrink-0" />
            <span>
              {lang === 'ta'
                ? 'பட்டன் போன் தமிழ் குரல் IVR சிமுலேட்டர்'
                : 'Button Phone Tamil Voice IVR Simulator'}
            </span>
          </h1>
          <p className="text-xs text-uzhavan-muted-strong mt-0.5">
            {lang === 'ta'
              ? 'சாதாரண கீபேட் போன் மூலம் உழவன்360 விற்பனை, சந்தை விலை, ஆர்டர், கட்டணம் மற்றும் FPO உதவியை சோதிக்கவும்.'
              : 'Test complete keypad phone access directly against live UZHAVAN360 backend workflows and database.'}
          </p>
        </div>
      </div>

      <ButtonPhoneSimulator defaultPhone={user?.phone || '9876543210'} />
    </div>
  );
}
