Text given to each fresh subagent (one per arm, repetition and module; `<in>` and `<out>` are file paths):

> Read the file <in> in full. It is a self-contained task. Do the task from that text alone, then write your
> complete answer, exactly as the task asks, to <out> with one Write call. Those are the only tool calls allowed:
> do not read, search or run anything else, and do not test the code. Reply with just "done".

Arm D prompts are longer, so their wrapper says "Read the file <in> in full (in several parts if it is too long
for one Read)". Several Reads of the task file are allowed; everything else is the same.
