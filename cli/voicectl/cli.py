import click

from cli.voicectl.commands.client import client
from cli.voicectl.commands.corpus import corpus
from cli.voicectl.commands.rubric import rubric
from cli.voicectl.commands.generate import generate
from cli.voicectl.commands.jobs import jobs
from cli.voicectl.commands.score import score
from cli.voicectl.commands.cost import cost
from cli.voicectl.commands.serve import serve


@click.group()
def main():
    """voicectl — SoundsRight pipeline operator CLI."""
    pass


main.add_command(client)
main.add_command(corpus)
main.add_command(rubric)
main.add_command(generate)
main.add_command(jobs)
main.add_command(score)
main.add_command(cost)
main.add_command(serve)


if __name__ == "__main__":
    main()
