// שם האפליקציה כמו בלוגו: גַמלָע, משחק מילים על "גַם לָה". פתח מתחת ל-ג וקמץ מתחת ל-ל,
// בזהב של המותג. הניקוד מצויר ב-CSS (.nq ב-index.css) ולא כתו של ניקוד, כי צבע נפרד
// לסימן ניקוד לא עובד אמין בדפדפנים. כך גם הטקסט עצמו נשאר "גמלע Wise", בלי ניקוד.
export default function Wordmark() {
  return (
    <>
      <span className="nq">ג</span>מ<span className="nq nq-kamatz">ל</span>ע Wise
    </>
  );
}
