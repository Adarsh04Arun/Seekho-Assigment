"use client";

import { Demo } from "./Demo";
import { Ready } from "./Ready";

export const ExampleView = () => <Ready>{(setup) => <Demo setup={setup} />}</Ready>;
