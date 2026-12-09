
"""
Four nodes and one supervisor.

The workflow:
1. Web research
2. Company enrichment
3. People research
4. Report writing

The supervisor decides which node executes next.
There are no uncontrolled agent loops.
"""

# ------------------------------------------
# 1. IMPORTS
# ------------------------------------------

import json
import os
import re

# TypedDict helps define the expected structure of LangGraph state.
from typing import TypedDict

# urlsplit extracts components such as hostname from a URL.
from urllib.parse import urlsplit

# Loads environment variables from a .env file.
from dotenv import load_dotenv

# LangGraph components used to construct the workflow.
from langgraph.graph import StateGraph, START, END

from langchain_core.messages import SystemMessage, HumanMessage

# langchain_groq used for LLM-based reasoning and report generation.
from langchain_groq import ChatGroq

# Our previously created Treg class.
# It handles web search, webpage extraction, company research and people search.
from treg_tools import Treg

# Security and data-validation helper functions.
from guardrails import valid_company, safe_url, public_data


# Load environment variables from the .env file.
# Examples: OPENAI_API_KEY, OPENAI_MODEL, TREG_API_KEY.
load_dotenv()


# ------------------------------------------
# 2. DEFINE THE GRAPH STATE
# ------------------------------------------

class State(TypedDict, total=False):
    """
    Defines the data structure shared between LangGraph nodes.

    Every node receives the current state and can return updates
    to this state.

    total=False means all declared keys are optional.
    """

    company: str       # Company name being researched.
    website: str       # Verified company website.
    evidence: list      # Research findings collected from sources.
    completed: list     # Names of nodes that have finished execution.
    warnings: list      # Errors, skipped tasks and incomplete research warnings.
    report: str         # Final generated sales research report.
    next: str           # Tells the graph which node should execute next.


# ------------------------------------------
# 3. MAIN RESEARCH FUNCTION
# ------------------------------------------

def run_research(name, demo=False):
    """
    Main entry point of the Sales Research Agent.

    Parameters:
        name:
            Name of the company to research.

        demo:
            True  -> Uses fictional offline sample data.
            False -> Performs actual research using Treg and OpenAI.

    Returns:
        A dictionary containing the final research report,
        collected evidence, warnings, API costs and execution status.
    """

    # Validate and normalize the company name before using it.
    name = valid_company(name)

    # Create a Treg instance for external research API calls.
    treg = Treg()

    # In demo mode, no OpenAI client is needed.
    #
    # In live mode, initialize the OpenAI client.
    # timeout=45 means wait up to 45 seconds for a response.
    # max_retries=0 disables automatic retries.
    llm = None if demo else ChatGroq(
    model=os.getenv("GROQ_MODEL"),
    temperature=0,
    api_key=os.getenv("GROQ_API_KEY"),
    timeout=45,
    max_retries=0,
    max_tokens=450
)


        # ------------------------------------------
    # 4. LLM HELPER FUNCTION
    # ------------------------------------------
    
    
def ask(instructions, data, max_tokens=350):
    """
    Send research data to Groq and return the generated response.

    Features:
    - Handles JSON serialization.
    - Limits input size.
    - Controls output tokens.
    - Retries Groq rate-limit errors.
    - Handles temporary API failures.
    """

    import json
    import time
    from groq import RateLimitError, APIConnectionError, APITimeoutError

    # No LLM is available in demo mode.
    if llm is None:
        return ""

    # Convert research data into JSON.
    try:
        payload = json.dumps(
            data,
            ensure_ascii=False,
            default=str
        )
    except (TypeError, ValueError) as exc:
        raise RuntimeError(
            f"Could not serialize research data: {exc}"
        ) from exc

    # Prevent excessively large prompts.
    max_input_chars = 20000

    if len(payload) > max_input_chars:
        payload = payload[:max_input_chars]

    # Keep output token requests within a controlled range.
    max_tokens = max(100, min(int(max_tokens), 450))

    messages = [
        SystemMessage(content=instructions),
        HumanMessage(content=payload)
    ]

    # Retry temporary rate-limit and connection failures.
    max_attempts = 3

    for attempt in range(max_attempts):
        try:
            response = llm.invoke(
                messages,
                max_tokens=max_tokens
            )

            content = response.content

            if isinstance(content, list):
                content = " ".join(
                    str(item.get("text", ""))
                    if isinstance(item, dict)
                    else str(item)
                    for item in content
                )

            return str(content).strip() if content else ""

        except RateLimitError as exc:
            if attempt == max_attempts - 1:
                raise RuntimeError(
                    "Groq rate limit exceeded after "
                    f"{max_attempts} attempts: {exc}"
                ) from exc

            # Wait before retrying.
            wait_seconds = 50 * (attempt + 1)

            print(
                f"Groq rate limit reached. "
                f"Retrying in {wait_seconds} seconds "
                f"(attempt {attempt + 1}/{max_attempts})."
            )

            time.sleep(wait_seconds)

        except (APIConnectionError, APITimeoutError) as exc:
            if attempt == max_attempts - 1:
                raise RuntimeError(
                    f"Groq connection failed: {exc}"
                ) from exc

            wait_seconds = 5 * (attempt + 1)

            print(
                f"Groq connection issue. "
                f"Retrying in {wait_seconds} seconds."
            )

            time.sleep(wait_seconds)

    
    # ------------------------------------------
    # 5. SHARED NODE FINISH HELPER
    # ------------------------------------------

    def finish(state, task, evidence=None, warning=None, **extra):
        """
        Standardizes how specialist nodes update the graph state.

        Parameters:
            state: Current graph state.
            task: Name of the completed node.
            evidence: Optional research finding.
            warning: Optional warning message.
            **extra: Any additional state fields to update.

        Returns:
            A dictionary containing state updates.
        """

        # Copy existing evidence so we don't modify the original list.
        rows = list(state['evidence'])

        # If new evidence is provided, assign it a unique sequential ID.
        if evidence is not None:

            rows.append({
                'id': len(rows) + 1,
                **evidence
            })

        # Return the updated state fields.
        return {

            # Existing evidence plus any new evidence.
            'evidence': rows,

            # Add the current task to the completed task list.
            'completed': state['completed'] + [task],

            # Preserve previous warnings and append the new warning,
            # but only when a warning was actually provided.
            'warnings': state['warnings'] + (
                [warning] if warning else []
            ),

            # Include any additional fields supplied by the node.
            **extra
        }


    # ------------------------------------------
    # 6. SUPERVISOR NODE
    # ------------------------------------------

    def supervisor(state):
        """
        Controls the execution order of the entire workflow.

        Checks which tasks are completed and selects the next task.

        Execution order:
            web -> company -> people -> writer -> end
        """

        # Define the fixed execution order.
        for task in ('web', 'company', 'people', 'writer'):

            # Find the first task that has not yet been completed.
            if task not in state['completed']:

                # Tell LangGraph which node should run next.
                return {'next': task}

        # If every task is complete, terminate the graph.
        return {'next': 'end'}


    # ------------------------------------------
    # 7. WEB RESEARCH NODE
    # ------------------------------------------

    def web(state):
        """
        Searches the web for company information.

        In live mode:
            1. Searches for the company's official website.
            2. Uses the LLM to identify a candidate homepage.
            3. Validates the candidate URL.
            4. Scrapes the verified webpage.
            5. Stores the findings as evidence.
        """

        # DEMO MODE:
        # Do not make external API calls.
        # Instead, insert fictional sample evidence.
        if demo:

            return finish(
                state,
                'web',
                {
                    'source': 'Offline fictional fixture',
                    'data': {
                        'description':
                        'Example software business; not a factual finding.'
                    }
                },

                # Demo mode has no real company website.
                website=''
            )


        # LIVE MODE:

        # Copy the existing evidence list.
        rows = list(state['evidence'])

        # Copy existing warnings.
        warnings = list(state['warnings'])

        # Initially, no verified website has been found.
        website = ''

        try:

            # STEP 1: Search the web using Treg.
            #
            # Example query:
            # "OpenAI official website company products recent news"
            #
            # public_data() sanitizes or filters the returned data.
            data = public_data(
                treg.search(
                    f"{name} official website company products recent news"
                )
            )


            # STEP 2: Save the search results as evidence.
            #
            # Assign the next sequential evidence ID.
            rows.append({
                'id': len(rows) + 1,
                'source': 'Treg web search',
                'data': data
            })


            # STEP 3: Ask the LLM to identify the official homepage.
            #
            # The LLM receives:
            # - Company name
            # - Search results
            #
            # It must return only an HTTPS homepage URL
            # or NONE if the result is ambiguous.
            candidate = ask(
                'Return only the official company HTTPS homepage URL '
                'from the search evidence, or NONE if ambiguous.',
                {
                    'company': name,
                    'search': data
                }
            ).strip()


            # STEP 4: Validate the candidate URL.
            #
            # safe_url() checks whether the URL is acceptable.
            #
            # urlsplit(candidate).hostname extracts the hostname.
            #
            # The hostname must also appear in the actual search results.
            if (
                safe_url(candidate)
                and urlsplit(candidate).hostname in json.dumps(data)
            ):

                # Accept the validated website.
                website = candidate

                # STEP 5: Scrape the company's webpage using Treg.
                page = public_data(
                    treg.scrape(website)
                )

                # Save the scraped webpage as additional evidence.
                rows.append({
                    'id': len(rows) + 1,
                    'source': website,
                    'data': page
                })


            else:

                # If the website cannot be verified,
                # skip further enrichment.
                warnings.append(
                    'Official domain could not be resolved; '
                    'enrichment skipped.'
                )


        # except Exception as exc:

        #     # Handle failures without stopping the entire graph.
        #     #
        #     # RuntimeError messages are included in the warning.
        #     # Other exception details are hidden behind a generic message.
        #     warnings.append(
        #         f'Web research incomplete: {type(exc).__name__}: '
        #         + (
        #             str(exc)
        #             if isinstance(exc, RuntimeError)
        #             else 'check configuration'
        #         )
        #     )
        
        except Exception as exc:
            import traceback

            traceback.print_exc()

            warning = (
                f"Web research incomplete: "
                f"{type(exc).__name__}: {str(exc)}"
            )

            print(warning)


        # Return updated state to LangGraph.
        return {

            'evidence': rows,

            'warnings': warnings,

            # Mark the web node as completed even if research failed.
            'completed': state['completed'] + ['web'],

            # Pass the discovered website to subsequent nodes.
            'website': website
        }


    # ------------------------------------------
    # 8. COMPANY ENRICHMENT NODE
    # ------------------------------------------

    def company(state):
        """
        Retrieves additional company-level information.

        Uses the verified website from the web node
        to identify the company's domain.

        Then calls Treg's company research tool.
        """

        # DEMO MODE: Insert fictional company information.
        if demo:

            return finish(
                state,
                'company',
                {
                    'source': 'Offline fictional fixture',
                    'data': {
                        'industry': 'Example technology services'
                    }
                }
            )


        # If no website was found by the web node,
        # company enrichment cannot continue.
        if not state['website']:

            return finish(
                state,
                'company',
                warning='Company enrichment skipped: missing domain.'
            )


        try:

            # Extract the hostname from the verified website.
            #
            # Example:
            # https://www.openai.com/about
            # hostname = www.openai.com
            #
            # removeprefix('www.') removes the www prefix.
            # Final domain = openai.com
            domain = (
                urlsplit(state['website'])
                .hostname
                .removeprefix('www.')
            )


            # Call Treg's company research tool.
            #
            # public_data() filters the returned information.
            #
            # finish() saves the result with a source and evidence ID.
            return finish(
                state,
                'company',
                {
                    'source': 'Treg company research: ' + domain,
                    'data': public_data(
                        treg.company(domain)
                    )
                }
            )


        except Exception as exc:

            # Record the failure as a warning instead of crashing
            # the complete research workflow.
            return finish(
                state,
                'company',
                warning=(
                    'Company enrichment failed: '
                    + (
                        str(exc)
                        if isinstance(exc, RuntimeError)
                        else type(exc).__name__
                    )
                )
            )


    # ------------------------------------------
    # 9. PEOPLE RESEARCH NODE
    # ------------------------------------------

    def people(state):
        """
        Searches for professional people associated with the company.

        Examples:
            CEO
            Founder
            Head of Sales
            Other relevant decision-makers

        Uses the verified company domain.
        """

        # DEMO MODE: Insert fictional people and roles.
        if demo:

            return finish(
                state,
                'people',
                {
                    'source': 'Offline fictional fixture',
                    'data': [
                        {'role': 'Example CEO'},
                        {'role': 'Example Head of Sales'}
                    ]
                }
            )


        # Without a verified website, domain-based people research
        # cannot continue.
        if not state['website']:

            return finish(
                state,
                'people',
                warning='People lookup skipped: missing domain.'
            )


        try:

            # Extract the company domain from its verified website.
            domain = (
                urlsplit(state['website'])
                .hostname
                .removeprefix('www.')
            )


            # Search for people associated with this company domain.
            #
            # treg.people() internally calls the configured
            # Treg people-search tool.
            return finish(
                state,
                'people',
                {
                    'source': 'Treg people search: ' + domain,
                    'data': public_data(
                        treg.people(domain)
                    )
                }
            )


        except Exception as exc:

            # Save an error warning without terminating the graph.
            return finish(
                state,
                'people',
                warning=(
                    'People lookup failed: '
                    + (
                        str(exc)
                        if isinstance(exc, RuntimeError)
                        else type(exc).__name__
                    )
                )
            )


    # ------------------------------------------
    # 10. WRITER NODE
    # ------------------------------------------

    def writer(state):
        """
        Generates the final sales research report.

        Uses the evidence collected by:
            1. Web node
            2. Company node
            3. People node

        The report is generated by the LLM in live mode.
        It is checked for valid evidence citations and
        unwanted contact details or URLs.
        """

        # DEMO MODE:
        # Generate a predefined fictional report.
        #
        # The [1], [2], [3] references correspond to the
        # evidence IDs created by the three demo nodes.
        if demo:

            report = (
                f'# {name} — DEMO ONLY\n\n'
                'Example software business [1]. '
                'Example technology sector [2]. '
                'Example decision-maker roles: CEO and Head of Sales [3].\n\n'
                '**Sales hypothesis:** explore workflow automation. '
                'This is fictional sample data, not live research.'
            )


        # If no research evidence was collected,
        # there is nothing reliable to summarize.
        elif not state['evidence']:

            report = (
                'No reliable evidence retrieved. '
                'No research brief generated.'
            )


        # LIVE MODE:
        # Generate the research report from collected evidence.
        else:

            try:

                # Ask the LLM to generate a structured sales report.
                report = ask(

                    # SYSTEM INSTRUCTIONS:
                    #
                    # Define the required sections.
                    # Require evidence citations.
                    # Prevent unsupported claims.
                    # Exclude contact details and URLs.
                    # Distinguish hypotheses from verified facts.
                    'Write a concise sales research brief with sections '
                    'Company overview, Products and news, Key people, '
                    'Sales hypotheses, and Limitations. '
                    'Cite every factual claim using evidence IDs like [1]. '
                    'Only include professional names and roles supported '
                    'by evidence; flag unverified employment. '
                    'Do not output contact details or URLs; '
                    'source list is appended by code. '
                    'Clearly label hypotheses. '
                    'Say unknown for missing data.',

                    # Pass the complete current graph state as input.
                    state
                )


                # STEP 1: Collect all valid evidence IDs.
                #
                # Example:
                # Evidence IDs = ['1', '2', '3']
                ids = {
                    str(row['id'])
                    for row in state['evidence']
                }


                # STEP 2: Extract citation IDs used by the LLM.
                #
                # Regex explanation:
                # \[     = matches an opening square bracket.
                # (\d+)  = captures one or more digits.
                # \]     = matches a closing square bracket.
                #
                # Example:
                # "Company overview [1] and products [2]"
                # Returns {'1', '2'}
                used = set(
                    re.findall(
                        r'\[(\d+)\]',
                        report
                    )
                )


                # STEP 3: Validate citations.
                #
                # Reject the report if:
                # 1. No citations were provided.
                # 2. Any citation refers to a nonexistent evidence ID.
                if not used or not used <= ids:

                    raise RuntimeError(
                        'Citation validation failed'
                    )


                # STEP 4: Check for unwanted URLs or email addresses.
                #
                # First pattern:
                # https?:// matches HTTP or HTTPS URLs.
                #
                # Second pattern:
                # Matches email-like strings.
                #
                # If either is found, reject the report.
                if re.search(
                    r'https?://|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}',
                    report
                ):

                    raise RuntimeError(
                        'Unexpected URL or contact detail in report'
                    )


            except Exception:

                # If OpenAI generation or validation fails,
                # do not return an unvalidated report.
                #
                # Save a warning and a fallback message.
                return finish(
                    state,
                    'writer',
                    warning=(
                        'Report generation or citation validation failed; '
                        'inspect evidence.'
                    ),
                    report='No validated report available.'
                )


        # Save the generated report and mark writer as completed.
        return finish(
            state,
            'writer',
            report=report
        )


    # ------------------------------------------
    # 11. BUILD THE LANGGRAPH WORKFLOW
    # ------------------------------------------

    # Create a StateGraph using our State schema.
    builder = StateGraph(State)


    # Register all five nodes with LangGraph.
    #
    # Each node is associated with a Python function.
    #
    # supervisor -> decides the next task.
    # web        -> performs web research.
    # company    -> retrieves company information.
    # people     -> searches for decision-makers.
    # writer     -> generates the final report.
    for key, fn in [
        ('supervisor', supervisor),
        ('web', web),
        ('company', company),
        ('people', people),
        ('writer', writer)
    ]:

        builder.add_node(key, fn)


    # Define the starting point of the graph.
    #
    # Every execution begins at the supervisor node.
    builder.add_edge(START, 'supervisor')


    # Configure conditional routing from the supervisor.
    #
    # The supervisor returns a dictionary such as:
    # {'next': 'web'}
    #
    # LangGraph reads state['next'] and routes execution
    # to the matching node.
    #
    # If next = 'end', execution terminates.
    builder.add_conditional_edges(

        'supervisor',

        # Read the next-node decision from the returned state.
        lambda s: s['next'],

        # Mapping between supervisor decisions and graph destinations.
        {
            'web': 'web',
            'company': 'company',
            'people': 'people',
            'writer': 'writer',
            'end': END
        }
    )


    # After each specialist node finishes,
    # send execution back to the supervisor.
    #
    # The supervisor then checks completed tasks
    # and chooses the next node.
    for task in ('web', 'company', 'people', 'writer'):

        builder.add_edge(
            task,
            'supervisor'
        )


    # ------------------------------------------
    # 12. COMPILE AND EXECUTE THE GRAPH
    # ------------------------------------------

    # Compile the graph definition into an executable workflow.
    graph = builder.compile()


    # Invoke the compiled graph with its initial state.
    result = graph.invoke(

        {
            # Company name to research.
            'company': name,

            # Initially, no website has been identified.
            'website': '',

            # No evidence has been collected yet.
            'evidence': [],

            # No nodes have completed execution.
            'completed': [],

            # No warnings exist initially.
            'warnings': []
        },

        # Safety limit for graph execution.
        # Prevents excessive graph iterations.
        config={
            'recursion_limit': 15
        }
    )


    # ------------------------------------------
    # 13. ADD FINAL EXECUTION METADATA
    # ------------------------------------------

    # Attach additional information to the final graph result.
    result.update(

        # Indicates whether this was demo or live research.
        demo=demo,

        # Convert Treg's micro-dollar spending into USD.
        treg_cost_usd=treg.cost / 1_000_000,

        # Include the history of Treg API calls.
        calls=treg.calls,

        # Mark the research as partial if any warnings exist.
        # Otherwise, mark it as successful.
        status='partial' if result['warnings'] else 'success'
    )


    # Return the final result to whoever called run_research().
    return result
