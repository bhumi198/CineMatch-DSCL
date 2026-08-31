import { createContext, useContext, useState, useEffect, useCallback } from "react";
import { postFeedback, getUserPrefs } from "../api/api";

const USER_ID = "user_1"; // single-user for now; extend with auth later

const UserContext = createContext(null);

export function UserProvider({ children }) {
  const [prefs, setPrefs] = useState({
    liked: [], disliked: [], watched: [], list: []
  });

  // Load prefs from backend on mount
  useEffect(() => {
    getUserPrefs(USER_ID)
      .then(p => setPrefs({ liked: p.liked||[], disliked: p.disliked||[], watched: p.watched||[], list: p.list||[] }))
      .catch(() => {
        // Fall back to localStorage if backend not running
        try {
          const stored = JSON.parse(localStorage.getItem("prefs") || "{}");
          setPrefs({ liked: stored.liked||[], disliked: stored.disliked||[], watched: stored.watched||[], list: stored.list||[] });
        } catch {}
      });
  }, []);

  // Persist to localStorage as backup
  useEffect(() => {
    localStorage.setItem("prefs", JSON.stringify(prefs));
  }, [prefs]);

  const sendFeedback = useCallback(async (movieName, action) => {
    try {
      await postFeedback(USER_ID, movieName, action);
    } catch {}

    setPrefs(prev => {
      const next = { ...prev, liked: [...prev.liked], disliked: [...prev.disliked], watched: [...prev.watched], list: [...prev.list] };

      if (action === "like") {
        if (!next.liked.includes(movieName)) next.liked.push(movieName);
        next.disliked = next.disliked.filter(t => t !== movieName);
      } else if (action === "dislike") {
        if (!next.disliked.includes(movieName)) next.disliked.push(movieName);
        next.liked = next.liked.filter(t => t !== movieName);
      } else if (action === "watched") {
        if (next.watched.includes(movieName)) {
          next.watched = next.watched.filter(t => t !== movieName);
        } else {
          next.watched.push(movieName);
        }
      } else if (action === "add_list") {
        if (!next.list.includes(movieName)) next.list.push(movieName);
      } else if (action === "remove_list") {
        next.list = next.list.filter(t => t !== movieName);
      }
      return next;
    });
  }, []);

  const isLiked     = (title) => prefs.liked.includes(title);
  const isDisliked  = (title) => prefs.disliked.includes(title);
  const isWatched   = (title) => prefs.watched.includes(title);
  const isInList    = (title) => prefs.list.includes(title);

  return (
    <UserContext.Provider value={{
      prefs, sendFeedback,
      isLiked, isDisliked, isWatched, isInList,
      userId: USER_ID
    }}>
      {children}
    </UserContext.Provider>
  );
}

export const useUser = () => useContext(UserContext);
