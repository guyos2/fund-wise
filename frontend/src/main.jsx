import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import Privacy from './Privacy.jsx'
import Terms from './Terms.jsx'
import Unsubscribe from './Unsubscribe.jsx'
import { startAnalytics } from './analytics'
import './index.css'

const Page = { '/privacy': Privacy, '/terms': Terms, '/unsubscribe': Unsubscribe }[window.location.pathname] || App

// לא בדף ההסרה מהודעות: הכתובת שלו מכילה מפתח אישי.
if (Page !== Unsubscribe) startAnalytics({ recordScreen: Page === App })

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <Page />
  </React.StrictMode>,
)
