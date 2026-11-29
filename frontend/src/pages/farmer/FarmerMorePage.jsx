import React from 'react';
import { Link } from 'react-router-dom';
import {
  Tractor,
  CalendarClock,
  Warehouse,
  History,
  Stethoscope,
  Truck,
  IndianRupee,
  Receipt,
  User,
  ArrowRight,
  Volume2,
  PhoneCall,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { speakTamilCue } from '../../utils/voiceCue';

export default function FarmerMorePage() {
  const { lang } = useAuth();

  const sections = [
    {
      to: '/farmer/farm?tab=expected',
      title: lang === 'ta' ? 'வரவிருக்கும் அறுவடை' : 'Expected Harvest',
      desc: lang === 'ta' ? 'அறுவடை தேதி & திட்டம்' : 'Upcoming harvest timeline',
      icon: CalendarClock,
    },
    {
      to: '/farmer/farm?tab=harvests',
      title: lang === 'ta' ? 'அறுவடை வரலாறு' : 'Harvest Records',
      desc: lang === 'ta' ? 'மகசூல் & சேமிப்பு பதிவு' : 'Recorded yield & storage',
      icon: Warehouse,
    },
    {
      to: '/farmer/farm?tab=resources',
      title: lang === 'ta' ? 'பண்ணை வளங்கள்' : 'Farm Resources',
      desc: lang === 'ta' ? 'விதை, உரம், டிராக்டர்' : 'Seeds, sprayers & tractors',
      icon: Tractor,
    },
    {
      to: '/farmer/memory',
      title: lang === 'ta' ? 'பண்ணை நினைவகம்' : 'Farm Memory & Ledger',
      desc: lang === 'ta' ? 'வரவு, செலவு & வரலாறு' : 'Crop history, income & expenses',
      icon: History,
    },
    {
      to: '/farmer/support',
      title: lang === 'ta' ? 'நிபுணர் உதவி' : 'Support Cases',
      desc: lang === 'ta' ? 'வழக்குகள் & நிபுணர் ஆலோசனை' : 'Expert advice & case updates',
      icon: Stethoscope,
    },
    {
      to: '/farmer/ivr-simulator',
      title: lang === 'ta' ? 'பட்டன் போன் IVR' : 'Button Phone IVR',
      desc: lang === 'ta' ? 'கீபேட் குரல் & மிஸ்டு கால்' : 'Keypad voice menu simulator',
      icon: PhoneCall,
    },
    {
      to: '/farmer/orders',
      title: lang === 'ta' ? 'ஆர்டர் & போக்குவரத்து' : 'Orders & Logistics',
      desc: lang === 'ta' ? 'வாகனம் & அனுப்புதல் நிலை' : 'Dispatch & delivery checkpoints',
      icon: Truck,
    },
    {
      to: '/farmer/payments?tab=pending',
      title: lang === 'ta' ? 'பணம் வரவு' : 'Payments',
      desc: lang === 'ta' ? 'நிலுவை & கணக்கு தீர்வு' : 'Pending & settled amounts',
      icon: IndianRupee,
    },
    {
      to: '/farmer/payments?tab=transactions',
      title: lang === 'ta' ? 'பரிவர்த்தனைகள்' : 'Transactions',
      desc: lang === 'ta' ? 'தவணைப் பணப் பதிவுகள்' : 'Installment ledger history',
      icon: Receipt,
    },
    {
      to: '/farmer/profile',
      title: lang === 'ta' ? 'சுயவிவரம்' : 'Profile',
      desc: lang === 'ta' ? 'பெயர், ஊர் & மொழி' : 'Edit details & language',
      icon: User,
    },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-semibold text-uzhavan-text">
            {lang === 'ta' ? 'மேலும் சேவைகள்' : 'Supporting Services'}
          </h1>
          <p className="text-xs text-uzhavan-muted-strong">
            {lang === 'ta' ? 'தேவையான சேவையைத் தேர்வு செய்யவும்' : 'Select any module below'}
          </p>
        </div>

        <button
          type="button"
          onClick={() =>
            speakTamilCue('அறுவடை, பண்ணை வளங்கள், பண்ணை நினைவகம், நிபுணர் உதவி, ஆர்டர், பணம் மற்றும் சுயவிவரம் இங்கு உள்ளன.')
          }
          className="inline-flex items-center gap-1.5 rounded-full border border-uzhavan-border bg-white px-3 py-1.5 text-xs font-semibold text-uzhavan-primary min-h-[38px]"
        >
          <Volume2 className="h-3.5 w-3.5 shrink-0" />
          <span>{lang === 'ta' ? 'கேட்க' : 'Listen'}</span>
        </button>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {sections.map((item) => {
          const Icon = item.icon;
          return (
            <Link
              key={item.title}
              to={item.to}
              className="card p-4 flex items-center justify-between gap-3 hover:border-uzhavan-primary transition-colors min-h-[76px]"
            >
              <div className="flex items-center gap-3 min-w-0">
                <div className="h-10 w-10 rounded-lg bg-uzhavan-primary-container text-uzhavan-primary flex items-center justify-center shrink-0">
                  <Icon className="h-5 w-5" />
                </div>
                <div className="min-w-0">
                  <div className="text-sm font-semibold text-uzhavan-text break-words">{item.title}</div>
                  <div className="text-xs text-uzhavan-muted-strong mt-0.5 break-words">{item.desc}</div>
                </div>
              </div>
              <ArrowRight className="h-4 w-4 text-uzhavan-primary shrink-0" />
            </Link>
          );
        })}
      </div>
    </div>
  );
}
