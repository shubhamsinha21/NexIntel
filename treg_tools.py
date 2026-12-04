
import os
import uuid
import json
import requests
import re


# Base URL of the Treg API.
# All API requests will be sent to this domain.
BASE = 'https://treg.to'


class Treg:

    def __init__(self):
        """
        Constructor: Runs automatically whenever we create a Treg object.

        Initializes the tracking variables required for API calls,
        budget management, and request safety.
        """

        # Total amount spent on API calls.
        # Initially, no money has been spent.
        self.cost = 0

        # Maximum allowed spending in USD.
        # Reads TREG_MAX_USD from environment variables.
        # If not configured, defaults to $0.20.
        #
        # Multiplying by 1,000,000 converts USD into micro-dollars.
        # Example: $0.20 = 200,000 micro-dollars.
        self.budget = int(float(os.getenv('TREG_MAX_USD', '0.20')) * 1_000_000)

        # Stores details of every API call made during this session.
        self.calls = []

        # Safety flag.
        # Once True, additional API calls are prevented.
        self.blocked = False


    def call(self, tool, body, method='POST'):
        """
        Makes an actual HTTP request to a Treg API tool.

        Parameters:
            tool   : Name of the Treg tool/endpoint.
            body   : Parameters or JSON payload sent to the API.
            method : HTTP method (POST by default, GET also supported).

        Returns:
            Normalized API output.

        Also tracks spending, request status, and failures.
        """

        # Calculate the remaining budget.
        # Example:
        # Budget = 200,000 micro-dollars
        # Spent  = 50,000 micro-dollars
        # Remaining = 150,000 micro-dollars
        remaining = self.budget - self.cost

        # Check whether another API request is allowed.
        #
        # Stop if:
        # 1. Requests have been blocked.
        # 2. No budget remains.
        # 3. Four API calls have already been made.
        if self.blocked or remaining <= 0 or len(self.calls) >= 4:
            raise RuntimeError('Research call or budget limit reached')

        # Create a record for this API request.
        # Initially, its status is marked as "started".
        entry = {
            'tool': tool,
            'status': 'started'
        }

        # Save the record in our call history.
        self.calls.append(entry)

        try:

            # Send the HTTP request to the Treg API.
            response = requests.request(

                # HTTP method: GET or POST.
                method,

                # Construct the complete API endpoint.
                # Example: https://treg.to/call/treg.web.search
                f'{BASE}/call/{tool}',

                # For GET requests, send parameters in the URL.
                # For POST requests, send data as a JSON body.
                **(
                    {'params': body}
                    if method == 'GET'
                    else {'json': body}
                ),

                # Authentication and request configuration headers.
                headers={

                    # API authentication token.
                    # Retrieved from environment variables.
                    'X-Treg-Token': os.environ['TREG_API_KEY'],

                    # Tells Treg the maximum amount this request
                    # is allowed to consume from the remaining budget.
                    'X-Treg-Route-Max-Cost':
                        f'{remaining / 1_000_000:.6f}',

                    # Apply strict filters specifically to people search.
                    **(
                        {'X-Treg-Route-Strict-Filters': '1'}
                        if tool == 'treg.people.search'
                        else {}
                    ),

                    # Custom metadata used to identify this feature.
                    'X-Treg-Meta': 'feature=sales-research',

                    # Generates a unique identifier for this request.
                    # Helps the API identify individual requests.
                    'Idempotency-Key': str(uuid.uuid4()),
                },

                # Maximum time to wait for the HTTP response.
                timeout=75
            )

        except requests.RequestException:

            # If the connection fails, we cannot reliably determine
            # whether the API processed the request or charged us.
            #
            # Therefore, block further calls to avoid duplicate charges.
            self.blocked = True

            # Update the local call history.
            entry['status'] = 'unknown charge; inspect Treg dashboard'

            # Raise a clean error without exposing connection details.
            raise RuntimeError(
                'Treg connection failed; further calls stopped'
            ) from None


        # Read the actual API charge from the response headers.
        # If the header is missing, assume zero.
        charge = int(
            response.headers.get('X-Treg-Cost-Micro', '0')
        )

        # Add this request's charge to the total spending.
        self.cost += charge

        # Update the request history with the final response details.
        entry.update(
            status=response.status_code,
            cost_micro=charge,
            call_id=response.headers.get('X-Treg-Call-Id')
        )


        # HTTP 202 means the request has been accepted
        # but is still being processed.
        #
        # Stop further calls until its status is checked.
        if response.status_code == 202:

            self.blocked = True

            raise RuntimeError(
                'Treg call pending; inspect dashboard before repeating'
            )


        # Check whether the API request failed.
        #
        # response.ok is False for unsuccessful HTTP status codes.
        # The second condition checks whether the upstream service failed.
        if not response.ok or response.headers.get('X-Treg-Upstream-Failed'):

            # Capture the first 2500 characters of the error response.
            detail = response.text[:2500]

            # Read the API key so we can prevent it from appearing
            # in the terminal logs.
            token = os.getenv('TREG_API_KEY', '')

            if token:
                detail = detail.replace(token, '[redacted]')

            # Print detailed error information in the local terminal.
            print(
                f'Treg {tool}: HTTP {response.status_code}: {detail}',
                flush=True
            )

            # Raise a shorter error for the application.
            raise RuntimeError(
                f'Treg tool {tool} failed '
                f'(HTTP {response.status_code}); '
                'see local terminal for details'
            )


        # Convert the successful JSON response into a Python object.
        data = response.json()


        # Check whether Treg explicitly indicates incomplete results.
        #
        # If incomplete is True, do not treat the response
        # as a complete research result.
        if isinstance(data, dict) and data.get('_treg', {}).get('incomplete'):

            raise RuntimeError('Treg returned incomplete results')


        # Return the normalized output if available.
        #
        # If the response contains:
        # {
        #     "output": {...}
        # }
        #
        # We return the value inside "output".
        #
        # Otherwise, return the complete response.
        #
        # Avoid returning non-dictionary data through .get().
        return data.get('output', data) if isinstance(data, dict) else data


    def configured(self, kind, default_tool, default_body):
        """
        Creates a configurable API request.

        Allows the API tool, HTTP method, and request body
        to be customized through environment variables.

        Parameters:
            kind        : Configuration category (SEARCH, SCRAPE, etc.)
            default_tool: Default Treg tool name.
            default_body: Default request payload.
        """

        # Read the configured tool name.
        # If not provided, use the default tool.
        tool = os.getenv(
            f'TREG_{kind}_TOOL',
            default_tool
        )

        # Read the configured HTTP method.
        # Default is POST.
        # Convert it to uppercase for consistency.
        method = os.getenv(
            f'TREG_{kind}_METHOD',
            'POST'
        ).upper()

        # Only GET and POST are supported.
        if method not in ('GET', 'POST'):
            raise RuntimeError('Configure GET or POST for ' + kind)


        # Read a custom JSON request-body template.
        # An empty string means no custom template is configured.
        template = os.getenv(
            f'TREG_{kind}_BODY',
            ''
        )


        # If a custom template exists, process its placeholders.
        if template:

            def substitute(v):
                """
                Recursively replaces placeholders in a JSON template.

                Supports:
                    - Dictionaries
                    - Lists
                    - Strings

                Example:
                    {"query": "{q}"}

                If q = "AI companies",
                result becomes:
                    {"query": "AI companies"}
                """

                # If the current value is a dictionary,
                # recursively process each value.
                if isinstance(v, dict):

                    return {
                        k: substitute(x)
                        for k, x in v.items()
                    }


                # If the current value is a list,
                # recursively process each list element.
                if isinstance(v, list):

                    return [
                        substitute(x)
                        for x in v
                    ]


                # If the current value is a string,
                # replace matching placeholders.
                if isinstance(v, str):

                    # Create the replacement dictionary.
                    #
                    # SEARCH:
                    # Adds a "query" alias for the default "q" value.
                    #
                    # PEOPLE:
                    # Adds a "domain" alias for "company_domain".
                    #
                    # Other kinds:
                    # Use the default body directly.
                    replacements = (
                        {
                            **default_body,
                            'query': default_body['q']
                        }
                        if kind == 'SEARCH'
                        else {
                            **default_body,
                            'domain': default_body['company_domain']
                        }
                        if kind == 'PEOPLE'
                        else default_body
                    )

                    # Replace every matching placeholder.
                    for k, x in replacements.items():

                        v = v.replace(
                            '{' + k + '}',
                            str(x)
                        )

                # Return the processed value.
                return v


            # Convert the JSON template string into a Python object.
            # Then replace all supported placeholders.
            body = substitute(json.loads(template))

        else:

            # If no custom template exists,
            # use the default request body.
            body = default_body


        # Finally, execute the configured API request.
        return self.call(tool, body, method)


    def search(self, query):
        """
        Searches the web using Treg's web search tool.

        Example:
            treg.search("AI startups in India")

        Default tool:
            treg.web.search
        """

        return self.configured(
            'SEARCH',
            'treg.web.search',
            {'q': query}
        )


    def scrape(self, url):
        """
        Extracts information/content from a given URL.

        Example:
            treg.scrape("https://example.com")

        Default tool:
            treg.web.extract
        """

        return self.configured(
            'SCRAPE',
            'treg.web.extract',
            {'url': url}
        )


    def company(self, domain):
        """
        Retrieves company-related information.

        If a dedicated company enrichment tool is not configured,
        it falls back to web search.

        Example:
            treg.company("openai.com")
        """

        # Check whether a dedicated company tool is configured.
        if not os.getenv('TREG_COMPANY_TOOL'):

            # If not configured, perform a targeted web search.
            # site: restricts results to the specified domain.
            return self.search(
                f'site:{domain} company overview industry '
                'headquarters products'
            )

        # If a dedicated company tool exists,
        # use the configured endpoint instead.
        return self.configured(
            'COMPANY',
            '',
            {'domain': domain}
        )


    def people(self, domain):
        """
        Searches for people associated with a company domain.

        Example:
            treg.people("openai.com")

        Default tool:
            treg.people.search
        """

        return self.configured(
            'PEOPLE',
            'treg.people.search',
            {'company_domain': domain}
        )
