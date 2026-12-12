;; Overtone (Clojure front end for the SuperCollider server). Untested in this repo.
(use 'overtone.live)
(definst beep [freq 440 dur 0.3]
  (* 0.2 (env-gen (perc 0.01 dur) :action FREE) (sin-osc freq)))
(beep 330)
