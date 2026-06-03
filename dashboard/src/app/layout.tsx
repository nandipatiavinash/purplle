import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'Retail CCTV Dashboard',
  description: 'Live retail analytics dashboard for CCTV pipeline monitoring and anomaly detection.',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-slate-950 text-slate-100 antialiased">{children}</body>
    </html>
  )
}
