*This activity has been created as part of the 42 curriculum by abani-am*

# System Architecture

<p align="center">
  <img src="./assets/architecture_pyramid.svg" alt="Agent Smith Pyramid Architecture" width="800"/>
</p>

## Description
**Agent Smith** is a from-scratch agentic framework that solves coding challenges autonomously. The agent reasons about a task, writes Python code, executes it in a secure sandbox, observes the result, and iterates until a solution is found. It is evaluated on two benchmarks: **MBPP** (algorithmic Python problems) and **SWE-bench** (real-world bug fixing in Dockerized repositories).

To place the project in context:

- **LLLM (Large Language Model):** The core engine that processes input and generates text or code, with no built-in ability to act on its own.
- **AI Assistant:** An LLM wrapped in a user interface (and optional tools) that responds reactively to human prompts one turn at a time.
- **AI Agent:** An LLM driven by an autonomous execution loop (`Thought -> Code -> Observation`) that plans, runs tools, inspects results, and iterates independently until the task is solved.

This project builds the third kind: the loop, the sandbox, and the MCP tool layer are all implemented by hand, without any agent-orchestration library.


## Resources

- [Generative & Agentic AI Basics](https://youtube.com/playlist?list=PLWd4nYaF_Vx69-39M81FEHqOS5xunjfUp&si=TCMqYSX9m9Hix7Ko)

- [Agent Loop](https://youtu.be/Zha_WTPDckI?si=JzAeAtxOoHVOQrjk)

- [MCP Server/Client](https://youtu.be/JkQsFL1bl7Y?si=bA5JGvI357X--Hym)

- [Docker (REVIEW)](https://youtube.com/playlist?list=PLzhWJrmO-SPX3iJF3oJsF-CteW2vnL54O&si=MqpR3psQoUXucCzC) and [Docker 2](https://youtube.com/playlist?list=PLFYZ2t2IEzy3CdJPqQib7t9vY5_BrOuq9&si=hCDxN9lTXNQVvMcG)

---

- [Python Sandbox](https://www.youtube.com/watch?v=cajWtVi_T0E)

- [Create a Python Sandbox for Agents to Run Code](https://www.youtube.com/watch?v=bm6jegefGyY)

- [Sandbox Escape](https://www.youtube.com/watch?v=fU4qethJYhU)
