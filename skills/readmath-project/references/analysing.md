# Getting to know a project

Read in this order and stop when the sheet is full. For a small repo read everything.

1. **The promise.** README, about line, package description, docs folder, website. Note claims. You will check them.
2. **The doors.** Where does a user enter? `main`, `bin`, `scripts`, exports, routes, screens, `Dockerfile` and `compose`, notebooks, workflow files.
3. **One trip.** Take the main use and follow it through the code from door to result. Write down each part it touches. This is the diagram. Draw what the code does, not what the folders are called.
4. **The needs.** Lock files and manifests for versions, code for environment variables, model names and file sizes, paid services, operating system calls, minimum GPU memory.
5. **The edges.** Error messages, `TODO`, disabled code, skipped tests, issues. They tell the limits honestly.
6. **The history.** First and last commit, releases, tags. `git log --stat -20` shows what is alive.
7. **The rights.** LICENSE, headers in copied files, submodules, licences of models, fonts, images and datasets. The strictest one can bind the rest.

## Check claims against code

| README says | Look at |
|---|---|
| works offline, private, on device | network calls, analytics, remote model names |
| supports X, Y, Z | an implementation or test for each one |
| fast, small, accurate | a benchmark script. None: measure it or drop the word |
| install with this command | run it in a clean environment |
| production ready, secure | tests, authentication, error handling, release history |

A false claim is removed. Tell the user where the code disagrees.

## Questions that differ by type

- **Library:** what is the smallest call that is useful? What does it return? Which versions are tested?
- **CLI:** what does it read, write and change? Can the user undo it?
- **Web or mobile app:** which screen is the reason it exists? Is there a live version? Does it need a backend?
- **API:** how do I authenticate, what does one call look like, what are the limits?
- **AI model:** which data, which metric, which failures, which hardware, whose licence?
- **Agent, MCP server, skill:** what may it touch? Which model and key? What does a run cost? What needs approval by a person?
- **Dataset:** one record, the source, consent and rights, size, known gaps.
- **Game or graphics:** the controls, what is original and what is an asset of someone else.
- **Infrastructure:** what does it create, what does it cost, how is it removed?
- **Research:** which command gives which table of the paper?
- **Hardware:** parts, voltages, wiring, what can be damaged?
- **Course or list:** for whom, in what order, how long, how are entries chosen?

A repo can be two types. Take the requirements of both, and let the main use decide the order.

## Several parts in one repo

Name each part in a short table: folder, what it does, how to start it. One picture shows how they talk to each other. Details go to a README in each folder.
