import MailAdmin from './components/MailAdmin';
import { Notifications } from './components/Notifications';

export default function App() {
  return (
    <Notifications>
      <div className="container" style={{ marginTop: '2rem' }}>
        <div className="row">
          <MailAdmin />
        </div>
      </div>
    </Notifications>
  );
}
