export default function Home() {
  return (
    <main className="min-h-screen flex flex-col items-center justify-center bg-gradient-to-br from-blue-50 to-cyan-100">
      <div className="bg-white/80 rounded-3xl shadow-xl px-8 py-12 max-w-lg w-full flex flex-col items-center">
        <h1 className="text-5xl md:text-6xl font-extrabold text-blue-900 mb-4 drop-shadow-sm text-center">Welcome to <span className="text-cyan-600">Instifier</span></h1>
        <p className="text-lg text-gray-700 mb-8 text-center">Easily discover, shortlist, and collaborate with top creators.</p>
        <div className="flex gap-6">
          <a href="/auth/login" className="px-6 py-2 rounded-lg bg-gradient-to-r from-blue-600 to-cyan-500 text-white font-semibold text-lg shadow hover:from-blue-700 hover:to-cyan-600 transition-all">Login</a>
          <a href="/auth/signup" className="px-6 py-2 rounded-lg bg-white border-2 border-cyan-400 text-cyan-700 font-semibold text-lg shadow hover:bg-cyan-50 transition-all">Sign Up</a>
        </div>
      </div>
    </main>
  );
}