// jest-dom adds custom jest matchers for asserting on DOM nodes.
import '@testing-library/jest-dom';
import { TextDecoder, TextEncoder } from 'util';

// react-router v7 needs these; CRA's jsdom environment does not provide them.
Object.assign(global, { TextDecoder, TextEncoder });
