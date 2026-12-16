{-# LANGUAGE OverloadedStrings #-}
-- Queries TidalCycles patterns with tidal-core (the Haskell pattern library, no SuperDirt, no sound card)
-- and checks the events. Build: see run_tidal.sh. Run: ./tidal-cases [--dump]
--   default: exact checks on whole-cycle onsets (rational times), exit 1 on any failure
--   --dump : one line per shared case "name<TAB>onsets" for the Strudel cross-check (cases.mjs)
module Main where

import Data.List (sortOn, intercalate)
import Data.Ratio (numerator, denominator)
import System.Environment (getArgs)
import System.Exit (exitFailure)
import Control.Monad (unless, forM_)
import Data.IORef

import Sound.Tidal.Pattern
import Sound.Tidal.Core
import Sound.Tidal.ParseBP ()
import Sound.Tidal.UI
import Sound.Tidal.Scales (scale)

showT :: Rational -> String
showT r | denominator r == 1 = show (numerator r)
        | otherwise = show (numerator r) ++ "/" ++ show (denominator r)

-- Onsets in cycles [c0, c1) as "time:value", sorted by time (same format as strudel_check.mjs).
onsets :: Show' a => Pattern a -> Rational -> Rational -> String
onsets p c0 c1 = unwords [ showT (start w) ++ ":" ++ sh (value e)
                         | e <- sortOn (fmap start . whole) (queryArc p (Arc c0 c1))
                         , Just w <- [whole e], start w == start (part e) ]

class Show' a where sh :: a -> String
instance Show' [Char] where sh = id
instance Show' Int where sh = show
instance Show' Double where sh v = if v == fromIntegral (round v :: Int) then show (round v :: Int) else show v

-- Cases shared with the Strudel cross-check, in the same order as cases.mjs.
shared :: [(String, String)]
shared =
  [ ("subdivide",     onsets ("bd*2 [sn cp]" :: Pattern String) 0 1)
  , ("euclid 3,8",    onsets ("bd(3,8)" :: Pattern String) 0 1)
  , ("euclid 5,8,2",  onsets ("bd(5,8,2)" :: Pattern String) 0 1)
  , ("euclid n-r",    onsets ("bd(5,8,2)" :: Pattern String) 0 1)  -- Strudel side writes (5,8,6)
  , ("alternate",     onsets ("<a b c>" :: Pattern String) 0 6)
  , ("fast 2",        onsets (fast 2 ("a b" :: Pattern String)) 0 1)
  , ("slow 2",        onsets (slow 2 ("a b" :: Pattern String)) 0 2)
  , ("rev",           onsets (rev ("a b c" :: Pattern String)) 0 1)
  , ("polymeter %4",  onsets ("{a b c}%4" :: Pattern String) 0 2)
  , ("polymeter",     onsets ("{a b, c d e}" :: Pattern String) 0 1)
  , ("elongate @",    onsets ("a@3 b" :: Pattern String) 0 1)
  , ("replicate !",   onsets ("a!2 b" :: Pattern String) 0 1)
  , ("ply 2",         onsets (ply 2 ("a b" :: Pattern String)) 0 1)
  , ("iter 4",        onsets (iter 4 ("a b c d" :: Pattern String)) 0 4)
  , ("every 3 rev",   onsets (every 3 rev ("a b" :: Pattern String)) 0 4)
  , ("random ?",      onsets ("x*8?" :: Pattern String) 0 4)
  , ("degradeBy 0.5", onsets (degradeBy 0.5 ("x*8" :: Pattern String)) 0 4)
  , ("choose |",      onsets ("[a|b|c]*4" :: Pattern String) 0 4)
  ]

main :: IO ()
main = do
  args <- getArgs
  if args == ["--dump"] then forM_ shared $ \(n, s) -> putStrLn (n ++ "\t" ++ s) else checks

checks :: IO ()
checks = do
  fails <- newIORef (0 :: Int)
  let expect label got want = do
        let ok = got == want
        unless ok (modifyIORef fails (+1))
        putStrLn ((if ok then "OK   " else "FAIL ") ++ label ++ ": " ++ got ++ (if ok then "" else "   (want " ++ want ++ ")"))
      look n = maybe "?" id (lookup n shared)
  expect "subdivision bd*2 [sn cp]" (look "subdivide") "0:bd 1/4:bd 1/2:sn 3/4:cp"
  expect "Bjorklund (3,8) = x..x..x." (look "euclid 3,8") "0:bd 3/8:bd 3/4:bd"
  -- the docs' table for the third parameter ("moving the pattern left by the number of steps")
  expect "(3,8,1) = ~ ~ x ~ ~ x ~ x" (onsets ("x(3,8,1)" :: Pattern String) 0 1) "1/4:x 5/8:x 7/8:x"
  expect "(3,8,2) = ~ x ~ ~ x ~ x ~" (onsets ("x(3,8,2)" :: Pattern String) 0 1) "1/8:x 1/2:x 3/4:x"
  expect "(3,8,3) = x ~ ~ x ~ x ~ ~" (onsets ("x(3,8,3)" :: Pattern String) 0 1) "0:x 3/8:x 5/8:x"
  expect "Bjorklund (5,8) rotated left by 2" (look "euclid 5,8,2") "0:bd 1/8:bd 3/8:bd 1/2:bd 3/4:bd"
  expect "<a b c> takes one per cycle" (look "alternate") "0:a 1:b 2:c 3:a 4:b 5:c"
  expect "slow 2 spreads one cycle over two" (look "slow 2") "0:a 1:b"
  expect "{a b c}%4 keeps 4 steps per cycle" (look "polymeter %4") "0:a 1/4:b 1/2:c 3/4:a 1:b 5/4:c 3/2:a 7/4:b"
  expect "a@3 b: a lasts 3/4" (look "elongate @") "0:a 3/4:b"
  expect "every 3 rev acts on cycles 0 and 3" (look "every 3 rev") "0:b 1/2:a 1:a 3/2:b 2:a 5/2:b 3:b 7/2:a"
  expect "iter 4 starts one step later each cycle" (look "iter 4")
    "0:a 1/4:b 1/2:c 3/4:d 1:b 5/4:c 3/2:d 7/4:a 2:c 9/4:d 5/2:a 11/4:b 3:d 13/4:a 7/2:b 15/4:c"
  -- randomness is a pure function of time: the same query twice gives the same events
  let r1 = onsets (degradeBy 0.5 ("x*16" :: Pattern String)) 0 64
      r2 = onsets (degradeBy 0.5 ("x*16" :: Pattern String)) 0 64
      kept = length (words r1)
  expect "x*8? is degradeBy 0.5" (look "random ?") (look "degradeBy 0.5")
  expect "degradeBy is deterministic across queries" (show (r1 == r2)) "True"
  let frac = fromIntegral kept / 1024 :: Double
  expect ("degradeBy 0.5 keeps about half of 1024 events (" ++ show kept ++ ")") (show (frac > 0.45 && frac < 0.55)) "True"
  -- querying one cycle alone gives the same events as that cycle inside a longer query
  let c5 = onsets (degradeBy 0.5 ("x*16" :: Pattern String)) 5 6
      in64 = unwords [w | w <- words r1, let t = takeWhile (/= ':') w, t `elem` words (unwords [showT (5 + fromIntegral k / 16) | k <- [0..15 :: Int]])]
  expect "a cycle queried alone matches the same cycle in a 64-cycle query" (show (c5 == in64)) "True"
  expect "scale \"major\" \"0 .. 7\"" (onsets (scale "major" ("0 .. 7" :: Pattern Int) :: Pattern Double) 0 1)
    "0:0 1/8:2 1/4:4 3/8:5 1/2:7 5/8:9 3/4:11 7/8:12"
  expect "scale \"minPent\" wraps the octave" (onsets (scale "minPent" ("0 5 6" :: Pattern Int) :: Pattern Double) 0 1) "0:0 1/3:12 2/3:15"
  n <- readIORef fails
  putStrLn (if n == 0 then "ALL TIDAL CHECKS PASSED" else show n ++ " TIDAL CHECK(S) FAILED")
  unless (n == 0) exitFailure
