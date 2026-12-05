APEX-Z 7.2  - a chess engine written in Zoomy
==============================================
(What each version added: CHANGELOG.md at the top of the repository.  The engine's own
history and the list of Features bits are in the header of Apex-Z.zmy.)

Full documentation: docs/APEX-Z.md at the top of the repository (features, UCI, books, tablebases, NNUE and its training tools).

Build:   python3 ../../../zoomy.py Apex-Z.zmy --native -o apexz
Run:     ./apexz            console game; type uci (or uciok) at the first prompt for UCI mode
UCI options: Threads, Hash (1-256 MB), OwnBook, Features (sum of feature bits; default 13537758150607)
Put apexz_book.txt (and optionally book.bin, a Polyglot book) next to the binary.

Files
  Apex-Z.zmy          the engine (search, evaluation, NNUE reader, Syzygy prober)
  SEARCH-ROADMAP.md   search experiments: what was tried, measured and kept or dropped
  depth_benchmark.md  time to reach depth 12..20 in the opening, Kiwipete and an endgame
  apexz_bench/        match scripts and results (RESULTS.md, RESULTS_v6.3.md)
  nnue/               network training and testing tools (sprt.py is the A/B tester)
  tablebase_dev/      Syzygy prober development and checks
  pg_test.py          Polyglot book check
