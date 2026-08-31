import { useState } from "react";
import { useUser } from "../context/UserContext";
import MovieCard from "../components/MovieCard";
import MovieModal from "../components/MovieModal";
import Navbar from "../components/Navbar";

export default function MyList() {
  const { prefs } = useUser();
  const [modalMovie, setModalMovie] = useState(null);

  const makeMovieObj = (title) => ({
    title,
    tmdb_id: 0,
    id: 0,
    genres: [],
    primary_genre: "",
    vote_average: 0,
    release_year: "",
    overview: "",
  });

  const Section = ({ title, emoji, movies, emptyMsg, accentClass }) => (
    <section className="mb-12">
      <div className="flex items-center gap-3 mb-5">
        <span className="text-2xl">{emoji}</span>
        <h2 className="text-white text-xl font-bold">{title}</h2>
        <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${accentClass}`}>
          {movies.length}
        </span>
      </div>
      {movies.length === 0 ? (
        <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl px-6 py-8 text-center">
          <p className="text-zinc-600 text-sm">{emptyMsg}</p>
        </div>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-3">
          {movies.map((title, i) => (
            <MovieCard key={title + i} movie={makeMovieObj(title)}
              onClick={() => setModalMovie(makeMovieObj(title))} />
          ))}
        </div>
      )}
    </section>
  );

  const totalMovies = new Set([...prefs.liked, ...prefs.disliked, ...prefs.watched, ...prefs.list]).size;

  return (
    <div className="min-h-screen bg-zinc-950 text-white">
      <Navbar onSearch={() => {}} onMovieSelect={() => {}} />

      <div className="pt-24 pb-16 px-4 max-w-7xl mx-auto">
        <div className="mb-10">
          <h1 className="text-3xl font-black" style={{ fontFamily: "Georgia, serif" }}>
            My <span className="text-amber-400">List</span>
          </h1>
          <p className="text-zinc-500 text-sm mt-1">{totalMovies} movie{totalMovies !== 1 ? "s" : ""} saved</p>
        </div>

        <Section
          title="Saved to Watch" emoji="🔖" movies={prefs.list}
          emptyMsg="No movies saved yet. Hit + on any movie card."
          accentClass="bg-amber-400/20 text-amber-400"
        />
        <Section
          title="Liked Movies" emoji="👍" movies={prefs.liked}
          emptyMsg="No liked movies yet. Like movies to get better recommendations."
          accentClass="bg-green-500/20 text-green-400"
        />
        <Section
          title="Watched Movies" emoji="✓" movies={prefs.watched}
          emptyMsg="No watched movies yet."
          accentClass="bg-blue-500/20 text-blue-400"
        />
        <Section
          title="Disliked Movies" emoji="👎" movies={prefs.disliked}
          emptyMsg="No disliked movies."
          accentClass="bg-red-500/20 text-red-400"
        />
      </div>

      {modalMovie && (
        <MovieModal
          movie={modalMovie}
          onClose={() => setModalMovie(null)}
          onMovieSelect={setModalMovie}
        />
      )}
    </div>
  );
}
