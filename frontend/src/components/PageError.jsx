import { Component } from 'react';

/** Keeps the menu and a way back when a page breaks, instead of an empty screen. */
export default class PageError extends Component {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div className="wrap py-20" role="alert">
        <h1>This page stopped working</h1>
        <p className="mt-4 max-w-[36rem] text-lg">Reload to try again. If it keeps happening, try another browser and tell us which one you used.</p>
        <button type="button" onClick={() => window.location.reload()} className="btn btn-primary mt-6">Reload the page</button>
      </div>
    );
  }
}
