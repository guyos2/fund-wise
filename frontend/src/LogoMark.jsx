// העמודות של אייקון האפליקציה (הקופה שלך, בזהב, מול קבוצת ההשוואה), בלי הרקע:
// הרקע הכהה מגיע מהאלמנט שעוטף אותן. המקור והגדלים: tools/icons/make_icons.py.
export default function LogoMark({ className = 'w-full h-full' }) {
  return (
    <svg viewBox="0 0 120 120" className={className} aria-hidden="true">
      <rect x="23" y="61" width="14" height="32" rx="4" fill="#475569" />
      <rect x="43" y="37" width="14" height="56" rx="4" fill="#475569" />
      <rect x="63" y="27" width="14" height="66" rx="4" fill="#fbbf24" />
      <rect x="83" y="49" width="14" height="44" rx="4" fill="#475569" />
    </svg>
  );
}
